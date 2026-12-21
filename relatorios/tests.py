from django.test import TestCase, override_settings

from reservas.test_avulsas import Cenario
from usuarios.models import Usuario
from .views import _consultar_filtrado


@override_settings(ROOT_URLCONF="relatorios.test_urls", DEMONSTRACAO=True)
class Relatorios(Cenario, TestCase):
    def setUp(self):
        super().setUp()
        self.cliente.force_login(self.prof)

    @property
    def cliente(self):
        return self.client

    def test_pessoal_emite_pdf_apenas_com_reservas_do_proprietario(self):
        pedido_proprio = self.pedir(self.item())
        pedido_alheio = self.pedir(self.item(lab=1, hora=10), autor=self.outro)
        resposta = self.client.get("/relatorios/pessoal/?pdf=1")
        self.assertEqual(resposta.status_code, 200)
        self.assertEqual(resposta["Content-Type"], "application/pdf")
        self.assertIn(b"%PDF", resposta.content[:10])
        self.assertIn("no-store", resposta["Cache-Control"])
        pessoais = _consultar_filtrado(self.prof, False, {})
        self.assertTrue(pessoais.filter(solicitacao=pedido_proprio).exists())
        self.assertFalse(pessoais.filter(solicitacao=pedido_alheio).exists())

    def test_professor_nao_acessa_relatorio_geral(self):
        self.assertEqual(self.client.get("/relatorios/geral/").status_code, 403)
        self.assertEqual(self.client.get("/relatorios/geral/?pdf=1").status_code, 403)

    def test_coordenacao_emite_relatorio_geral_com_filtros(self):
        self.pedir(self.item())
        self.client.force_login(self.coord)
        resposta = self.client.get("/relatorios/geral/?pdf=1&situacao=pendente&de=2026-01-01&ate=2026-12-31")
        self.assertEqual(resposta.status_code, 200)
        self.assertTrue(resposta.content.startswith(b"%PDF"))
        self.assertIn(b"reservalab-geral", resposta["Content-Disposition"].encode())

    def test_rejeita_intervalo_invertido_e_estado_desconhecido(self):
        resposta = self.client.get("/relatorios/pessoal/?pdf=1&de=2026-12-31&ate=2026-01-01")
        self.assertEqual(resposta.status_code, 200)
        self.assertContains(resposta, "data inicial deve ser anterior")
        resposta = self.client.get("/relatorios/pessoal/?pdf=1&situacao=hack")
        self.assertEqual(resposta.status_code, 200)
        self.assertContains(resposta, "Faça uma escolha válida")

    def test_anonimo_precisa_autenticar(self):
        self.client.logout()
        self.assertEqual(self.client.get("/relatorios/pessoal/").status_code, 302)
