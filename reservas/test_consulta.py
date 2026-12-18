from datetime import timedelta

from django.conf import settings
from django.core.management import call_command
from django.test import TestCase, override_settings

from usuarios.models import Usuario
from .models import Reserva


@override_settings(DEMONSTRACAO=True)
class Consulta(TestCase):
    @classmethod
    def setUpTestData(cls):
        call_command("demonstracao")
        cls.bloco = Reserva.objects.order_by("data", "hora_inicio").first()
        cls.data = cls.bloco.data

    def setUp(self):
        self.client.force_login(Usuario.objects.get(username="prof.demo"))

    def grade(self, **filtros):
        resposta = self.client.get("/agenda/", {"data": self.data.isoformat()} | filtros)
        self.assertNotContains(resposta, "@campus.example")
        return resposta.context["calendario"]["blocos"]

    def test_semana_e_filtros(self):
        blocos = self.grade()
        self.assertEqual(len(blocos), 90)
        self.assertEqual(blocos[0]["start"], f"{self.data - timedelta(days=self.data.weekday())}T07:00:00")
        self.assertTrue(blocos[-1]["end"].endswith("T22:00:00"))
        self.assertEqual({b["estado"] for b in blocos}, {"aprovado", "disponivel", "bloqueado", "pendente"})
        self.assertEqual(len(self.grade(turno="manha")), 6 * (settings.TURNOS["manha"][2] - 7))
        outro = self.grade(laboratorio=Reserva.objects.get(data=self.data, hora_inicio="19:00").laboratorio_id)
        self.assertTrue(any(b["detalhes"].get("Professor") == "Clara Freitas" for b in outro))
        self.assertTrue(all(b["estado"] == "disponivel" for b in self.grade(data="2025-01-01")))

    def test_filtros_invalidos(self):
        for dados in [{"turno": "xyz"}, {"data": "9999-12-31"}, {"laboratorio": "abc"}]:
            resposta = self.client.get("/agenda/", dados)
            self.assertContains(resposta, "Limpar filtros")
            self.assertNotContains(resposta, "Modelagem de tabelas")

    def test_paineis_e_propriedade(self):
        resposta = self.client.get("/inicio/")
        self.assertEqual(resposta.context["futuras"], 4)
        self.assertEqual(resposta.context["pendentes"], 0)
        self.assertEqual(resposta.context["proxima"].solicitacao.usuario.username, "prof.demo")
        self.client.force_login(Usuario.objects.get(username="coord.demo"))
        resposta = self.client.get("/inicio/")
        self.assertEqual(resposta.context["ativos"], 2)
        self.assertEqual(resposta.context["pendentes"], 4)
        self.assertEqual(resposta.context["pedidos"], 4)
        self.assertIsNone(resposta.context["proxima"])

    def test_consulta_somente_leitura(self):
        outra = Reserva.objects.filter(solicitacao__usuario__username="docente.demo").first()
        for rota, codigo in [("/agenda/", 405), (f"/reservas/{outra.pk}/cancelar/", 404),
                             (f"/reservas/{outra.pk}/editar/", 404)]:
            self.assertEqual(self.client.post(rota, {"status": "cancelado"}).status_code, codigo)
        outra.refresh_from_db()
        self.assertNotEqual(outra.status, "cancelado")
        self.client.logout()
        self.assertEqual(self.client.get("/agenda/").status_code, 302)
