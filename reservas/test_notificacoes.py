from datetime import datetime, time, timedelta
from unittest.mock import patch

from django.db import transaction
from django.test import TestCase, override_settings
from django.urls import reverse
from django.utils import timezone

from notificacoes.models import Notificacao
from notificacoes.servicos import destino_notificacao
from .eventos import entregar_pendentes
from .gestao import cancelar, editar
from .models import EventoReserva, Ocupacao, PeriodoLetivo, Solicitacao
from .prazos import reconciliar
from .programacoes import programar, propor, responder
from .servicos import decidir
from .test_avulsas import Cenario


@override_settings(DEMONSTRACAO=True)
class AvisosReservas(Cenario, TestCase):
    """Usa o serviço da PB25 e as rotas reais do projeto."""

    def conferir(self, pedido, evento, pessoa):
        registro = EventoReserva.objects.get(solicitacao=pedido, evento=evento, destinatario=pessoa)
        self.assertIsNotNone(registro.entregue_em)
        aviso = Notificacao.objects.get(chave_ocorrencia=f"reserva:{registro.pk}")
        self.assertEqual(aviso.destinatario, pessoa)
        self.assertEqual(aviso.evento, evento)
        self.assertEqual(aviso.mensagem, registro.mensagem)
        self.assertEqual(aviso.referencia, f"solicitacao:{pedido.pk}")
        return aviso

    def test_decisao_parcial_sino_historico_e_leitura(self):
        pedido = self.pedir(self.item(), self.item(hora=9))
        a, b = pedido.reservas.order_by("pk")
        inicial = self.conferir(pedido, "solicitacao", self.coord)
        self.assertEqual(destino_notificacao(inicial), reverse("central_reservas"))
        self.client.force_login(self.coord)
        self.assertContains(self.client.get(reverse("inicio")), inicial.mensagem)
        destino = destino_notificacao(inicial)
        resposta = self.client.post(destino, {
            f"decisao_{a.pk}": "aprovado", f"decisao_{b.pk}": "recusado", f"motivo_{b.pk}": "Reunião PB25",
        })
        self.assertRedirects(resposta, destino)
        self.assertEqual(pedido.estado, "Parcialmente aprovado")
        self.assertTrue(Ocupacao.objects.filter(reserva=a).exists())
        self.assertFalse(Ocupacao.objects.filter(reserva=b).exists())
        aviso = self.conferir(pedido, "decisao", self.prof)
        self.assertIn("aprovado", aviso.mensagem)
        self.assertIn("recusado", aviso.mensagem)
        self.assertIn("Reunião PB25", aviso.mensagem)
        self.assertEqual(destino_notificacao(aviso), reverse("minhas_reservas"))
        lista = reverse("notificacoes:lista")
        leitura = reverse("notificacoes:marcar_lida", args=[aviso.pk])
        for pessoa in (self.outro, self.coord):
            self.client.force_login(pessoa)
            self.assertNotContains(self.client.get(reverse("inicio")), aviso.mensagem)
            self.assertNotContains(self.client.get(lista), aviso.mensagem)
            self.assertEqual(self.client.post(leitura).status_code, 404)
        self.client.force_login(self.prof)
        self.assertContains(self.client.get(reverse("inicio")), aviso.mensagem)
        self.assertContains(self.client.get(destino_notificacao(aviso) + "?aba=historico"), "Reunião PB25")
        self.assertRedirects(self.client.post(leitura), lista)
        self.assertNotContains(self.client.get(reverse("inicio")), aviso.mensagem)
        self.assertContains(self.client.get(lista), aviso.mensagem)
        self.assertEqual(Notificacao.objects.count(), 2)

    def test_contrato_de_entrega(self):
        # Reproduz uma ocorrência anterior à PB25, ainda sem registro de entrega.
        pedido = self.pedir(self.item())
        registro = EventoReserva.objects.create(
            solicitacao=pedido, destinatario=self.prof, evento="decisao", mensagem="Evento anterior",
        )
        with patch("notificacoes.servicos.criar_notificacao", side_effect=RuntimeError("indisponível")):
            with self.assertRaises(RuntimeError):
                entregar_pendentes()
        registro.refresh_from_db()
        self.assertIsNone(registro.entregue_em)
        self.assertEqual(entregar_pendentes(), 1)
        aviso = self.conferir(pedido, "decisao", self.prof)
        self.client.force_login(self.prof)
        self.client.post(reverse("notificacoes:marcar_lida", args=[aviso.pk]))
        EventoReserva.objects.filter(pk=registro.pk).update(entregue_em=None)
        self.assertEqual(entregar_pendentes(), 1)
        self.assertEqual(entregar_pendentes(), 0)
        repetido = self.conferir(pedido, "decisao", self.prof)
        self.assertEqual(aviso.pk, repetido.pk)
        self.assertTrue(repetido.lida)

    def test_falha_na_entrega_desfaz_pedido(self):
        with patch("notificacoes.servicos.criar_notificacao", side_effect=RuntimeError("indisponível")):
            with self.assertRaises(RuntimeError):
                self.pedir(self.item())
        self.assertFalse(Solicitacao.objects.filter(reservas__data=self.dia).exists())
        self.assertFalse(Ocupacao.objects.filter(data=self.dia).exists())
        self.assertFalse(EventoReserva.objects.exists())
        self.assertFalse(Notificacao.objects.exists())

    def test_reversao_apos_gravar_decisao(self):
        pedido = self.pedir(self.item())
        bloco = pedido.reservas.get()
        with transaction.atomic():
            decidir(self.coord, {bloco.pk: ("recusado", "Reunião")})
            self.conferir(pedido, "decisao", self.prof)
            transaction.set_rollback(True)
        self.assertEqual(pedido.estado, "Pendente")
        self.assertTrue(Ocupacao.objects.filter(reserva=bloco).exists())
        self.assertFalse(EventoReserva.objects.filter(evento="decisao").exists())
        self.assertFalse(Notificacao.objects.filter(destinatario=self.prof).exists())

    def test_aprovacao_edicao_cancelamento_e_expiracao(self):
        propria = self.pedir(self.item(hora=11), autor=self.coord)
        self.conferir(propria, "aprovacao", self.coord)
        pedido = self.pedir(self.item())
        novo = editar(self.prof, pedido.reservas.get(), self.labs[1], self.dia, time(10),
                      self.disciplina, "Turma B", "Redes")
        cancelar(self.prof, novo, "bloco")
        for pessoa in (self.prof, self.coord):
            self.conferir(novo.solicitacao, "edicao", pessoa)
            self.conferir(novo.solicitacao, "cancelamento", pessoa)
        pendente = self.pedir(self.item())
        limite = timezone.make_aware(datetime.combine(self.dia, time(8))) + timedelta(minutes=21)
        with patch("django.utils.timezone.now", return_value=limite):
            reconciliar()
            reconciliar()
        self.conferir(pendente, "expiracao", self.prof)

    def test_contraproposta_e_resposta(self):
        pedido = programar(self.prof, PeriodoLetivo.objects.first(), self.dia, self.dia, [self.item()],
                           disciplina=self.disciplina, turma="A", descricao_atividade="Redes")
        oferta = propor(self.coord, pedido, [pedido.reservas.get().pk], [self.item(1, 10)], "Troca de sala")
        self.conferir(pedido, "contraproposta", self.prof)
        responder(self.prof, oferta, "aceita")
        for pessoa in (self.prof, self.coord):
            self.conferir(pedido, "resposta", pessoa)

    def test_bloqueio_e_desativacao(self):
        primeiro = self.pedir(self.item())
        segundo = self.pedir(self.item(hora=10))
        self.client.force_login(self.coord)
        lab = self.labs[0]
        url = reverse("bloqueios", args=[lab.pk])
        dados = {"data": self.dia, "inicio": 8, "fim": 9, "motivo": "Manutenção PB25"}
        previa = self.client.post(url, dados).context["previa"]
        self.assertRedirects(self.client.post(url, dict(dados, previa=previa)), url)
        self.assertIn("Manutenção PB25", self.conferir(primeiro, "bloqueio", self.prof).mensagem)
        url = reverse("desativar_lab", args=[lab.pk])
        previa = self.client.get(url).context["previa"]
        self.assertRedirects(self.client.post(url, {"previa": previa}), reverse("laboratorios"))
        self.conferir(segundo, "desativacao", self.prof)
