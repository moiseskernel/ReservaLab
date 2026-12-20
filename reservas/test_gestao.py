from datetime import datetime, time, timedelta
from unittest.mock import patch

from django.core.exceptions import PermissionDenied, ValidationError
from django.test import TestCase, override_settings
from django.utils import timezone

from .gestao import cancelar, editar, cancelar_por_desativacao, disciplina_tem_reservas
from .models import Ocupacao, Reserva
from .test_avulsas import Cenario


@override_settings(DEMONSTRACAO=True)
class Gestao(Cenario, TestCase):
    def setUp(self):
        super().setUp()
        self.bloco = self.pedir(self.item()).reservas.get()
        self.inicio = timezone.make_aware(datetime.combine(self.dia, time(8)))
        self.url = f"/laboratorios/{self.labs[0].pk}/bloqueios/"

    def mudar(self, pessoa, hora):
        return editar(pessoa, self.bloco, self.labs[0], self.dia, time(hora),
                      self.disciplina, "Turma B", "Atividade")

    def test_edicao_do_professor(self):
        self.bloco.status = "aprovado"
        self.bloco.save()
        self.pedir(self.item(hora=9))
        with self.assertRaises(ValidationError):
            self.mudar(self.prof, 9)
        self.assertTrue(Ocupacao.objects.filter(reserva=self.bloco).exists())
        novo = self.mudar(self.prof, 10)
        self.assertEqual(novo.status, "pendente")
        self.assertEqual(novo.anterior.solicitacao.turma, "2A")
        self.assertFalse(Ocupacao.objects.filter(reserva=self.bloco).exists())

    def test_edicao_administrativa(self):
        self.assertEqual(self.mudar(self.coord, 9).status, "pendente")
        self.bloco = self.pedir(self.item()).reservas.get()
        self.bloco.status = "aprovado"
        self.bloco.save()
        self.assertEqual(self.mudar(self.coord, 10).status, "aprovado")

    def test_permissoes(self):
        self.client.force_login(self.outro)
        for rota in ("editar", "cancelar"):
            url = f"/reservas/{self.bloco.pk}/{rota}/"
            self.assertEqual(self.client.post(url).status_code, 404)
            self.assertEqual(self.client.get(url).status_code, 404)
        with self.assertRaises(PermissionDenied):
            self.mudar(self.outro, 10)
        self.assertEqual(self.client.post(self.url).status_code, 403)

    def test_prazo(self):
        outro = self.pedir(self.item(lab=1), motivo="Turmas").reservas.get()
        Reserva.objects.filter(pk__in=[outro.pk, self.bloco.pk]).update(status="aprovado")
        limite = self.inicio + timedelta(minutes=20)
        with patch("django.utils.timezone.now", return_value=limite):
            self.assertEqual(cancelar(self.prof, self.bloco, "bloco"), 1)
        with patch("django.utils.timezone.now", return_value=limite + timedelta(microseconds=1)):
            for pessoa in [self.coord, self.prof]:
                with self.assertRaises(ValidationError):
                    cancelar(pessoa, outro, "bloco")
        self.assertTrue(Ocupacao.objects.filter(reserva=outro).exists())

    def test_bloqueio_reconfere_impacto(self):
        self.client.force_login(self.coord)
        dados = {"data": self.dia, "inicio": 8, "fim": 10, "motivo": "Manutenção"}
        previa = self.client.post(self.url, dados).context["previa"]
        self.pedir(self.item(hora=9))
        resposta = self.client.post(self.url, dict(dados, previa=previa))
        self.assertContains(resposta, "Impacto alterado")
        self.assertEqual(Reserva.objects.filter(data=self.dia, status="pendente").count(), 2)
        self.assertRedirects(self.client.post(self.url, dict(dados, previa=resposta.context["previa"])), self.url)
        self.assertEqual(Reserva.objects.filter(data=self.dia, status="cancelado").count(), 2)
        item = Ocupacao.objects.filter(data=self.dia).first()
        self.assertEqual(item.bloqueio.justificativa, "Manutenção")
        liberar = f"/laboratorios/{item.laboratorio_id}/liberar/{item.bloqueio_id}/"
        self.client.post(liberar, {"motivo": "Serviço concluído"})
        self.assertFalse(Ocupacao.objects.filter(pk=item.pk).exists())

    def test_bloqueio_parcial(self):
        self.client.force_login(self.coord)
        self.bloco.status = "aprovado"
        self.bloco.save()
        dados = {"data": self.dia, "inicio": 8, "fim": 10, "motivo": "Manutenção"}
        with patch("django.utils.timezone.now", return_value=self.inicio + timedelta(minutes=21)):
            resposta = self.client.post(self.url, dados)
            self.assertContains(resposta, "fora do prazo")
            self.client.post(self.url, dict(dados, previa=resposta.context["previa"]))
        self.assertTrue(Ocupacao.objects.filter(reserva=self.bloco).exists())
        self.assertEqual(Ocupacao.objects.filter(data=self.dia, bloqueio__isnull=False).count(), 1)

    def test_desativacao_laboratorio(self):
        self.client.force_login(self.coord)
        url = f"/laboratorios/{self.labs[0].pk}/desativar/"
        previa = self.client.get(url).context["previa"]
        self.assertRedirects(self.client.post(url, {"previa": previa}), "/laboratorios/")
        self.bloco.refresh_from_db()
        self.assertEqual(self.bloco.status, "cancelado")
        self.assertFalse(self.bloco.laboratorio.ativo)

    def test_integracao_contas(self):
        self.assertTrue(disciplina_tem_reservas(self.disciplina))
        with self.assertRaises(ValidationError):
            cancelar_por_desativacao(self.coord, self.prof, [])
        ids = Reserva.objects.filter(solicitacao__usuario=self.prof).values_list("pk", flat=True)
        self.assertEqual(cancelar_por_desativacao(self.coord, self.prof, list(ids)), 5)
