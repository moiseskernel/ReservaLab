from secrets import token_urlsafe

from django.contrib.staticfiles.testing import StaticLiveServerTestCase
from django.test import TestCase, override_settings
from django.urls import reverse
from django.utils import timezone
from playwright.sync_api import sync_playwright

from reservas.models import Reserva
from reservas.servicos import decidir
from reservas.test_avulsas import Cenario
from usuarios.models import Usuario


@override_settings(ROOT_URLCONF="verificacoes.urls_pb24", DEMONSTRACAO=True)
class DadosDashboard(Cenario, TestCase):
    def test_professor_recebe_indicadores_pessoais_e_atalhos_filtrados(self):
        self.client.force_login(self.prof)
        base = self.client.get(reverse("inicio")).context
        pedido = self.pedir(self.item())
        resposta = self.client.get(reverse("inicio"))
        self.assertEqual(resposta.context["pendentes"], base["pendentes"] + 1)
        self.assertEqual(resposta.context["futuras"], base["futuras"])
        self.assertContains(resposta, "Aguardando aprovação")
        self.assertContains(resposta, reverse("minhas_reservas") + "?status=pendente")

        bloco = pedido.reservas.get()
        decidir(self.coord, {bloco.pk: (Reserva.Status.APROVADO, "")})
        resposta = self.client.get(reverse("inicio"))
        self.assertEqual(resposta.context["pendentes"], base["pendentes"])
        self.assertEqual(resposta.context["futuras"], base["futuras"] + 1)
        self.assertEqual(resposta.context["proxima"].status, Reserva.Status.APROVADO)
        self.assertEqual(resposta.context["proxima"].solicitacao.usuario_id, self.prof.pk)
        self.assertEqual(resposta.context["laboratorios"], 3)

    def test_coordenacao_recebe_indicadores_solicitacoes_e_intervalo_validado(self):
        self.client.force_login(self.coord)
        base = self.client.get(reverse("inicio"), {"escala": "mes"}).context
        pedido = self.pedir(self.item())
        resposta = self.client.get(reverse("inicio"), {"escala": "mes"})
        self.assertEqual(resposta.context["pendentes"], base["pendentes"] + pedido.reservas.count())
        self.assertEqual(resposta.context["pedidos"], base["pedidos"] + 1)
        self.assertLessEqual(len(resposta.context["recentes"]), 5)
        self.assertEqual(resposta.context["recentes"][0].pk, pedido.pk)
        self.assertGreaterEqual(resposta.context["utilizacao"]["capacidade"], 0)
        self.assertGreaterEqual(resposta.context["livres"], 0)
        self.assertGreaterEqual(resposta.context["ocupados"], 0)

        resposta = self.client.get(reverse("inicio"), {"de": "2000-01-01", "ate": "2000-01-02"})
        self.assertContains(resposta, "Sem capacidade disponível.")
        resposta = self.client.get(reverse("inicio"), {"de": "2026-12-02"})
        self.assertTrue(resposta.context["filtros_utilizacao"].errors)
        self.assertContains(resposta, "Informe as duas datas")

    def test_dados_gerais_so_sao_consultados_pelo_coordenador(self):
        self.pedir(self.item())
        self.client.force_login(self.prof)
        resposta = self.client.get(reverse("inicio"))
        self.assertNotContains(resposta, "Solicitações recentes")
        self.assertNotContains(resposta, "Utilização planejada")


@override_settings(ROOT_URLCONF="verificacoes.urls_pb24", DEMONSTRACAO=True)
class DashboardNavegador(StaticLiveServerTestCase):
    host = "127.0.0.1"

    def setUp(self):
        from django.core.management import call_command

        call_command("demonstracao")
        senha = token_urlsafe()
        self.senha = senha
        for usuario in Usuario.objects.all():
            usuario.set_password(senha)
            usuario.tema = "claro"
            usuario.save(update_fields=["password", "tema"])

    def test_paineis_sao_legiveis_em_temas_e_tamanhos_aprovados(self):
        with sync_playwright() as motor:
            navegador = motor.chromium.launch(headless=True)
            pagina = navegador.new_page(viewport={"width": 1440, "height": 900}, locale="pt-BR")
            pagina.set_default_timeout(8000)
            for perfil, usuario in (("professor", "prof.demo"), ("coordenador", "coord.demo")):
                pagina.goto(self.live_server_url + f"/entrar/{perfil}/")
                pagina.fill("#id_usuario", usuario)
                pagina.fill("#id_senha", self.senha)
                pagina.locator("form.campos button.primario").click()
                pagina.wait_for_url("**/inicio/")
                for largura, altura in ((1440, 900), (768, 1024), (390, 844)):
                    pagina.set_viewport_size({"width": largura, "height": altura})
                    for tema in ("claro", "escuro"):
                        atual = pagina.locator("html").get_attribute("data-tema")
                        if atual != tema:
                            with pagina.expect_response(
                                lambda r: r.url.endswith("/preferencias/tema/") and r.request.method == "POST",
                            ):
                                pagina.locator("button[data-tema]").click()
                        self.assertEqual(pagina.locator("html").get_attribute("data-tema"), tema)
                        self.assertLessEqual(
                            pagina.evaluate("document.documentElement.scrollWidth"),
                            pagina.evaluate("window.innerWidth"),
                        )
                        if perfil == "coordenador":
                            self.assertEqual(pagina.locator(".indicadores > a").count(), 4)
                            if pagina.locator("#grafico-utilizacao").count():
                                self.assertTrue(pagina.locator("#grafico-utilizacao").is_visible())
                        else:
                            self.assertEqual(pagina.locator(".indicadores > a").count(), 4)
                    if perfil == "coordenador":
                        pagina.goto(self.live_server_url + "/inicio/?de=2000-01-01&ate=2000-01-02")
                        self.assertIn("Sem capacidade disponível", pagina.locator("body").inner_text())
                pagina.context.clear_cookies()
            navegador.close()
