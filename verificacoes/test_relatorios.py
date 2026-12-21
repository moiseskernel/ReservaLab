from secrets import token_urlsafe

from django.contrib.staticfiles.testing import StaticLiveServerTestCase
from django.core.management import call_command
from django.test import override_settings
from playwright.sync_api import sync_playwright

from usuarios.models import Usuario


@override_settings(ROOT_URLCONF="verificacoes.urls_pb29", DEMONSTRACAO=True)
class RelatoriosNavegador(StaticLiveServerTestCase):
    host = "127.0.0.1"

    def setUp(self):
        call_command("demonstracao")
        self.senha = token_urlsafe()
        Usuario.objects.update(tema="claro")
        for usuario in Usuario.objects.all():
            usuario.set_password(self.senha)
            usuario.save(update_fields=["password"])

    def test_formularios_e_download_em_tamanhos_e_temas(self):
        with sync_playwright() as motor:
            navegador = motor.chromium.launch(headless=True)
            pagina = navegador.new_page(viewport={"width": 1440, "height": 900}, locale="pt-BR")
            erros = []
            pagina.on("pageerror", lambda erro: erros.append(str(erro)))
            pagina.set_default_timeout(8000)

            def entrar(perfil, usuario):
                pagina.goto(self.live_server_url + f"/entrar/{perfil}/")
                pagina.fill("#id_usuario", usuario)
                pagina.fill("#id_senha", self.senha)
                pagina.locator("form.campos button.primario").click()
                pagina.wait_for_url("**/inicio/")

            for perfil, usuario, rota in (("professor", "prof.demo", "pessoal"),
                                          ("coordenador", "coord.demo", "geral")):
                entrar(perfil, usuario)
                pagina.goto(self.live_server_url + f"/relatorios/{rota}/")
                self.assertTrue(pagina.get_by_role("heading", name=f"Relatório {rota}").is_visible())
                if perfil == "professor":
                    self.assertEqual(pagina.locator("#id_professor").count(), 0)
                else:
                    self.assertEqual(pagina.locator("#id_professor").count(), 1)
                for largura, altura in ((1440, 900), (768, 1024), (390, 844)):
                    pagina.set_viewport_size({"width": largura, "height": altura})
                    for tema in ("claro", "escuro"):
                        if pagina.locator("html").get_attribute("data-tema") != tema:
                            pagina.locator("button[data-tema]").click()
                            pagina.wait_for_timeout(80)
                        self.assertEqual(pagina.locator("html").evaluate("el => el.scrollWidth <= innerWidth"), True)
                        self.assertTrue(pagina.get_by_label("De").is_visible())
                with pagina.expect_download() as download:
                    pagina.get_by_role("button", name="Baixar PDF").click()
                self.assertTrue(download.value.suggested_filename.endswith(".pdf"))
                pagina.set_viewport_size({"width": 1440, "height": 900})
                pagina.get_by_role("button", name="Sair da conta").click()
                pagina.wait_for_url("**/")
            navegador.close()
        self.assertEqual(erros, [])
