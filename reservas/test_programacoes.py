from concurrent.futures import ThreadPoolExecutor
from threading import Barrier
from datetime import datetime, time, timedelta
from unittest.mock import patch

from django.core.exceptions import PermissionDenied, ValidationError
from django.db import connections
from django.test import TestCase, TransactionTestCase, override_settings
from django.utils import timezone

from .gestao import cancelar
from .models import Configuracao, DataIndisponivel, EventoReserva, Ocupacao, PeriodoLetivo, Reserva
from .prazos import reconciliar
from .programacoes import programar, propor, responder
from .test_avulsas import Cenario


@override_settings(DEMONSTRACAO=True)
class Programacoes(Cenario, TestCase):
    def setUp(self):
        super().setUp()
        self.periodo = PeriodoLetivo.objects.first()
        self.ate = self.dia + timedelta(days=35)
        self.itens = [(self.labs[0].pk, dia, time(h)) for dia in [self.dia, self.ate] for h in (8, 9)]

    def serie(self, autor=None):
        return programar(autor or self.prof, self.periodo, self.dia, self.ate, self.itens,
                         disciplina=self.disciplina, turma="A", descricao_atividade="Redes")

    def oferta(self):
        pedido = self.serie()
        b = pedido.reservas.order_by("pk").first()
        return propor(self.coord, pedido, [b.pk], [self.item(1, 10), self.item(1, 11)], "Alterar turno")

    def test_semanal_e_limites(self):
        self.client.force_login(self.prof)
        Configuracao.objects.update(max_blocos=1, max_periodicos=2)
        self.pedir(self.item())
        DataIndisponivel.objects.create(periodo=self.periodo, data=self.dia + timedelta(days=7), descricao="Recesso")
        dados = {"periodo": self.periodo.pk, "de": self.dia, "ate": self.ate, "dias": [self.dia.weekday()],
                 "laboratorios": [self.labs[0].pk], "horas": [8, 9]}
        url = "/reservas/periodica/"
        previa = self.client.post(url, dados)
        self.assertContains(previa, "Recesso")
        self.assertContains(previa, "ocupado")
        livres = list(previa.context["livres"])
        self.assertEqual(len(livres), 9)
        dados.update(etapa="confirmar", itens=livres, turma="Turma 3", descricao_atividade="Teste",
                     disciplina=self.disciplina.pk)
        self.assertRedirects(self.client.post(url, dados), "/reservas/minhas/")
        self.assertEqual(Reserva.objects.filter(solicitacao__programacao__isnull=False).count(), 9)
        with self.assertRaises(ValidationError):
            previa_invalida = self.itens + [self.item(hora=12)]
            programar(self.prof, self.periodo, self.dia, self.ate, previa_invalida, disciplina=self.disciplina,
                      turma="T", descricao_atividade="Atividade")

    def test_cancelamento(self):
        pedido = self.serie(self.coord)
        a, b, c, d = pedido.reservas.order_by("pk")
        self.assertEqual(a.status, "aprovado")
        self.assertEqual(cancelar(self.coord, a, "bloco"), 1)
        self.assertEqual(cancelar(self.coord, b, "dia"), 1)
        self.assertEqual(cancelar(self.coord, c, "futuras"), 2)
        self.assertEqual(pedido.reservas.filter(status="cancelado").count(), 4)

    def test_proposta_e_conflito(self):
        oferta = self.oferta()
        self.assertEqual(oferta.solicitacao.reservas.filter(status="pendente").count(), 3)
        self.assertFalse(Ocupacao.objects.filter(data=self.dia, hora_inicio=time(8)).exists())
        self.assertFalse(Ocupacao.objects.filter(data=self.dia, laboratorio=self.labs[1]).exists())
        self.pedir(self.item(1, 11), autor=self.outro)
        with self.assertRaises(PermissionDenied):
            responder(self.outro, oferta, "aceita")
        with self.assertRaises(ValidationError):
            responder(self.prof, oferta, "aceita")
        self.assertFalse(Ocupacao.objects.filter(data=self.dia, hora_inicio=time(10)).exists())
        oferta.refresh_from_db()
        self.assertEqual(oferta.status, "aguardando")
        responder(self.prof, oferta, "recusada")
        with self.assertRaises(ValidationError):
            responder(self.prof, oferta, "aceita")

    def test_aceitar_e_proteger_destinatario(self):
        oferta = self.oferta()
        url = f"/contrapropostas/{oferta.pk}/responder/"
        self.client.force_login(self.outro)
        self.assertEqual(self.client.post(url, {"resposta": "aceita"}).status_code, 404)
        self.client.force_login(self.prof)
        self.assertContains(self.client.get("/reservas/minhas/"), "Alterar turno")
        self.assertRedirects(self.client.post(url, {"resposta": "aceita"}), "/reservas/minhas/")
        self.assertEqual(oferta.solicitacao.reservas.filter(status="aprovado").count(), 2)
        self.assertEqual(Ocupacao.objects.filter(data=self.dia, laboratorio=self.labs[1]).count(), 2)

    def test_expira_no_primeiro_afetado(self):
        pedido = self.serie()
        primeiro = pedido.reservas.order_by("pk").first()
        inicio = timezone.make_aware(datetime.combine(self.dia, time(8)))
        with patch("django.utils.timezone.now", return_value=inicio - timedelta(hours=1)):
            oferta = propor(self.coord, pedido, [primeiro.pk], [self.item(hora=12)], "Ajuste")
        self.assertEqual(oferta.prazo, inicio)
        with patch("django.utils.timezone.now", return_value=inicio):
            with self.assertRaises(ValidationError):
                responder(self.prof, oferta, "aceita")
            self.assertEqual(reconciliar(), 0)
        self.assertEqual(EventoReserva.objects.filter(solicitacao=pedido, evento="expiracao").count(), 1)

    def test_prazo_e_dois_labs(self):
        pedido = self.serie()
        primeiro = pedido.reservas.order_by("pk").first()
        agora = timezone.now()
        with patch("django.utils.timezone.now", return_value=agora):
            oferta = propor(self.coord, pedido, [primeiro.pk], [self.item(1, 9)], "Turmas simultâneas")
        self.assertEqual(oferta.prazo, agora + timedelta(hours=24))
        with self.assertRaises(ValidationError):
            responder(self.prof, oferta, "aceita")
        responder(self.prof, oferta, "aceita", "Turmas A e B")
        self.assertEqual(Ocupacao.objects.filter(data=self.dia, hora_inicio=time(9)).count(), 2)

@override_settings(DEMONSTRACAO=True)
class ConcorrenciaOferta(Cenario, TransactionTestCase):
    def test_aceite_e_pedido_simultaneos(self):
        pedido = programar(self.prof, PeriodoLetivo.objects.first(), self.dia, self.dia, [self.item()],
                           disciplina=self.disciplina, turma="A", descricao_atividade="Redes")
        oferta = propor(self.coord, pedido, [pedido.reservas.get().pk], [self.item(1, 10), self.item(1, 11)], "Troca")
        barreira = Barrier(2)

        def tentar(aceite):
            try:
                barreira.wait(timeout=10)
                if aceite:
                    responder(self.prof, oferta, "aceita")
                else:
                    self.pedir(self.item(1, 11), autor=self.outro)
                return True
            except ValidationError:
                return False
            finally:
                connections.close_all()

        with ThreadPoolExecutor(max_workers=2) as grupo:
            resultados = list(grupo.map(tentar, [True, False]))
        self.assertCountEqual(resultados, [True, False])
        self.assertEqual(Ocupacao.objects.filter(data=self.dia).count(), 2 if resultados[0] else 1)
        self.assertEqual(pedido.reservas.filter(status="aprovado").count(), 2 if resultados[0] else 0)
