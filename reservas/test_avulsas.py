from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, time, timedelta
from threading import Barrier
from unittest.mock import patch

from django.core.exceptions import PermissionDenied, ValidationError
from django.core.management import call_command
from django.db import connections
from django.test import Client, TestCase, TransactionTestCase, override_settings
from django.utils import timezone

from laboratorios.models import Laboratorio
from usuarios.models import Usuario
from .models import DataIndisponivel, EventoReserva, Ocupacao, PeriodoLetivo, Reserva, Solicitacao
from .prazos import reconciliar
from .servicos import decidir, solicitar


class Cenario:
    def setUp(self):
        call_command("demonstracao")
        self.prof = Usuario.objects.get(username="prof.demo")
        self.outro = Usuario.objects.get(username="docente.demo")
        self.coord = Usuario.objects.get(username="coord.demo")
        self.disciplina = self.prof.disciplinas_validas.first()
        self.labs = list(Laboratorio.objects.all())
        self.dia = timezone.localdate() + timedelta(days=8)
        if self.dia.weekday() == 6:
            self.dia += timedelta(days=1)

    def item(self, lab=0, hora=8):
        return self.labs[lab].pk, self.dia, time(hora)

    def pedir(self, *itens, autor=None, motivo=""):
        return solicitar(autor or self.prof, itens, self.disciplina, "2A", "Aula prática", motivo)


@override_settings(DEMONSTRACAO=True)
class Avulsas(Cenario, TestCase):
    def test_parcial_e_recusa_atomica(self):
        pedido = self.pedir(self.item(), self.item(hora=9))
        a, b = pedido.reservas.order_by("pk")
        with self.assertRaises(PermissionDenied):
            decidir(self.prof, {a.pk: ("aprovado", "")})
        with self.assertRaises(ValidationError):
            decidir(self.coord, {a.pk: ("aprovado", ""), b.pk: ("recusado", " ")})
        self.assertEqual(pedido.estado, "Pendente")
        decidir(self.coord, {a.pk: ("aprovado", ""), b.pk: ("recusado", "Conselho de classe")})
        self.assertEqual(pedido.estado, "Parcialmente aprovado")
        self.assertTrue(Ocupacao.objects.filter(reserva=a).exists())
        self.assertFalse(Ocupacao.objects.filter(reserva=b).exists())
        with self.assertRaises(ValidationError):
            decidir(self.coord, {a.pk: ("recusado", "Alteração")})
        self.assertEqual(EventoReserva.objects.filter(destinatario=self.prof).count(), 1)

    def test_conflito_e_coordenador(self):
        pedido = self.pedir(self.item(), autor=self.coord)
        self.assertEqual(pedido.estado, "Aprovado")
        with self.assertRaises(ValidationError):
            self.pedir(self.item(hora=10), self.item())
        self.assertEqual(Reserva.objects.filter(data=self.dia).count(), 1)

    def test_datas_invalidas(self):
        for dia in [self.dia + timedelta(days=6-self.dia.weekday()),
                    timezone.localdate() - timedelta(days=1),
                    self.dia + timedelta(days=31)]:
            with self.assertRaises(ValidationError):
                self.pedir((self.labs[0].pk, dia, time(7)))
        periodo = PeriodoLetivo.objects.first()
        DataIndisponivel.objects.create(periodo=periodo, data=self.dia, descricao="Recesso")
        with self.assertRaisesMessage(ValidationError, "Recesso"):
            self.pedir(self.item())
        PeriodoLetivo.objects.update(ativo=False)
        with self.assertRaisesMessage(ValidationError, "período letivo"):
            self.pedir(self.item())

    def test_validacoes(self):
        for itens in [[self.item(0), self.item(1)], [self.item(), self.item()],
                      [self.item(hora=h) for h in range(7, 14)], [self.item(hora=22)]]:
            with self.assertRaises(ValidationError):
                self.pedir(*itens)
        self.prof.vinculos.update(status="recusado")
        with self.assertRaises(ValidationError):
            self.pedir(self.item())

    def test_reversao_do_evento(self):
        with patch("reservas.servicos.registrar", side_effect=RuntimeError), self.assertRaises(RuntimeError):
            self.pedir(self.item())
        self.assertFalse(Reserva.objects.filter(data=self.dia).exists())
        self.assertFalse(Ocupacao.objects.filter(data=self.dia).exists())

    def test_prazos(self):
        pedido = self.pedir(self.item(), self.item(lab=1), motivo="Duas turmas")
        a, b = pedido.reservas.order_by("pk")
        inicio = timezone.make_aware(datetime.combine(self.dia, time(8)))
        with patch("django.utils.timezone.now", return_value=inicio + timedelta(minutes=20)):
            decidir(self.coord, {a.pk: ("aprovado", "")})
            b.refresh_from_db()
            self.assertEqual(b.status, "pendente")
        with patch("django.utils.timezone.now", return_value=inicio + timedelta(minutes=20, microseconds=1)):
            reconciliar()
            self.assertEqual(reconciliar(), 0)
            b.refresh_from_db()
            self.assertEqual(b.status, "expirado")
        with patch("django.utils.timezone.now", return_value=inicio + timedelta(hours=1)):
            reconciliar()
            a.refresh_from_db()
            self.assertEqual(a.status, "concluido")
        self.assertEqual(EventoReserva.objects.filter(evento="expiracao", solicitacao=pedido).count(), 1)
        self.assertFalse(Ocupacao.objects.filter(data=self.dia).exists())


@override_settings(DEMONSTRACAO=True)
class Corridas(Cenario, TransactionTestCase):
    def disputar(self, pares):
        barreira = Barrier(2)

        def enviar(par):
            autor, lab = par
            try:
                barreira.wait(timeout=10)
                self.pedir(self.item(lab), autor=autor, motivo="Duas turmas")
                return True
            except ValidationError:
                return False
            finally:
                connections.close_all()

        with ThreadPoolExecutor(max_workers=2) as grupo:
            self.assertCountEqual(list(grupo.map(enviar, pares)), [True, False])

    def test_mesmo_horario(self):
        self.disputar([(self.prof, 0), (self.outro, 0)])
        self.assertEqual(Ocupacao.objects.filter(data=self.dia).count(), 1)
        self.assertEqual(Solicitacao.objects.filter(reservas__data=self.dia).count(), 1)

    def test_terceiro_laboratorio(self):
        self.pedir(self.item())
        self.disputar([(self.prof, 1), (self.prof, 2)])
        self.assertEqual(Ocupacao.objects.filter(data=self.dia).count(), 2)


@override_settings(DEMONSTRACAO=True)
class Telas(Cenario, TestCase):
    def dados(self):
        return {
            "tipo": "avulsa", "disciplina": self.disciplina.pk, "turma": "Minha turma A",
            "descricao_atividade": "Projeto de redes", "grade-TOTAL_FORMS": 2, "grade-INITIAL_FORMS": 0,
            "grade-0-laboratorio": self.labs[0].pk, "grade-0-data": self.dia, "grade-0-horas": [8, 9],
            "grade-1-laboratorio": self.labs[1].pk, "grade-1-data": self.dia + timedelta(days=7),
            "grade-1-horas": [10], "usuario": self.outro.pk, "status": "aprovado",
        }

    def test_acesso_e_propriedade(self):
        for url in ["/reservas/nova/", "/reservas/minhas/", "/central/reservas/", "/calendario-letivo/"]:
            self.assertEqual(self.client.get(url).status_code, 302)
        cliente = Client(enforce_csrf_checks=True)
        cliente.force_login(self.prof)
        self.assertEqual(cliente.post("/reservas/nova/", self.dados()).status_code, 403)
        self.client.force_login(self.prof)
        for url in ["/central/reservas/", "/calendario-letivo/"]:
            self.assertEqual(self.client.get(url).status_code, 403)
            self.assertEqual(self.client.post(url, {}).status_code, 403)
        resposta = self.client.post("/reservas/nova/", self.dados())
        self.assertRedirects(resposta, "/reservas/minhas/")
        pedido = Solicitacao.objects.get(turma="Minha turma A")
        self.assertEqual(pedido.usuario, self.prof)
        self.assertEqual(pedido.reservas.filter(status="pendente").count(), 3)
        self.client.force_login(self.outro)
        self.assertNotContains(self.client.get("/reservas/minhas/"), pedido.turma)

    def test_conflito_apos_previa_e_laboratorio_inativo(self):
        self.client.force_login(self.prof)
        url = "/reservas/nova/"
        dados = self.dados()
        self.assertEqual(self.client.post(url, dict(dados, acao="conferir")).json(), {"justificar": False})
        self.assertFalse(Reserva.objects.filter(data=self.dia).exists())
        self.pedir(self.item(hora=9), autor=self.outro)
        self.assertContains(self.client.post(url, dados), "Horário indisponível")
        self.labs[1].ativo = False
        self.labs[1].save()
        self.assertIn("erro", self.client.post(url, dict(dados, acao="conferir")).json())
        self.assertEqual(self.client.post(url, dados).status_code, 200)
        self.assertFalse(Solicitacao.objects.filter(turma=dados["turma"]).exists())

    def test_recusa_em_massa_e_historico(self):
        pedido = self.pedir(self.item(), self.item(hora=9), self.item(hora=10))
        a, b, c = pedido.reservas.order_by("pk")
        self.client.force_login(self.coord)
        url = "/central/reservas/"
        self.assertEqual(len(self.client.get(url, {"data": self.dia}).context["blocos"]), 3)
        resposta = self.client.post(url, {
            f"decisao_{a.pk}": "aprovado", f"decisao_{b.pk}": "recusado", f"decisao_{c.pk}": "recusado",
            "motivo_comum": "Conselho", f"motivo_{c.pk}": "Prova",
        })
        self.assertRedirects(resposta, url)
        self.assertEqual(Ocupacao.objects.filter(data=self.dia).count(), 1)
        self.assertEqual(self.pedir(self.item(hora=9), autor=self.outro).estado, "Pendente")
        self.client.force_login(self.prof)
        historico = self.client.get("/reservas/minhas/?aba=historico")
        # O sino também exibe a decisão no cabeçalho de ambas as abas.
        for texto in ["<p>Conselho</p>", "<p>Prova</p>", "Parcialmente aprovado"]:
            self.assertContains(historico, texto)
        atuais = self.client.get("/reservas/minhas/")
        self.assertNotContains(atuais, "<p>Conselho</p>")
        self.assertEqual(dict(atuais.context["grupos"])[pedido], [a])

    def test_filtros_preservam_dados_originais(self):
        pedido = self.pedir(self.item(), self.item(lab=1, hora=9))
        a, b = pedido.reservas.order_by("pk")
        decidir(self.coord, {a.pk: ("aprovado", ""), b.pk: ("recusado", "Sem equipamento")})
        self.labs[1].nome = "Nome atualizado"
        self.labs[1].save()
        self.disciplina.nome = "Disciplina atualizada"
        self.disciplina.save()
        self.client.force_login(self.prof)
        tela = self.client.get("/reservas/minhas/", {
            "aba": "historico", "status": "recusado", "laboratorio": b.laboratorio_id, "data": self.dia,
        })
        self.assertContains(tela, b.nome_laboratorio)
        self.assertContains(tela, pedido.nome_disciplina)
        self.assertContains(tela, "<p>Sem equipamento</p>")
        self.assertEqual(tela.context["grupos"], [(pedido, [b])])
        self.assertNotContains(tela, "Disciplina atualizada")
        atuais = self.client.get("/reservas/minhas/?status=recusado")
        self.assertNotContains(atuais, "<p>Sem equipamento</p>")
        self.assertFalse(atuais.context["grupos"])

    def test_limites_e_calendario(self):
        self.client.force_login(self.coord)
        url = "/calendario-letivo/"
        dados = {"acao": "limites", "max_blocos": 0, "max_periodicos": 6, "antecedencia_maxima_dias": 7}
        self.assertContains(self.client.post(url, dados), "positivo")
        self.assertRedirects(self.client.post(url, dict(dados, max_blocos=2)), url)
        with self.assertRaisesMessage(ValidationError, "antecedência"):
            self.pedir(self.item())
        self.assertContains(self.client.post(url, {
            "acao": "periodo", "nome": "Inválido", "inicio": self.dia, "fim": self.dia - timedelta(days=1),
        }), "posterior")
        self.assertRedirects(self.client.post(url, {
            "acao": "excecao", "periodo": PeriodoLetivo.objects.first().pk, "data": self.dia,
            "descricao": "Feriado local",
        }), url)
        self.assertTrue(DataIndisponivel.objects.filter(data=self.dia).exists())
