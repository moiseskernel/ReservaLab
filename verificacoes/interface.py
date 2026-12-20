from pathlib import Path
from secrets import token_urlsafe

from django.contrib.staticfiles.testing import StaticLiveServerTestCase
from django.core.management import call_command
from django.test import override_settings
from playwright.sync_api import sync_playwright

from reservas.models import Reserva
from usuarios.models import Usuario


@override_settings(DEMONSTRACAO=True)
class Interface(StaticLiveServerTestCase):
    host = "127.0.0.1"

    def test_fluxos(self):
        call_command("demonstracao")
        senha = token_urlsafe()
        for usuario in Usuario.objects.all():
            usuario.set_password(senha)
            usuario.save(update_fields=["password"])
        dia = Reserva.objects.order_by("data").first().data.isoformat()
        pasta = Path(".local/revisao")
        pasta.mkdir(exist_ok=True, parents=True)
        erros = []
        with sync_playwright() as motor:
            navegador = motor.chromium.launch(channel="msedge", headless=True)
            for largura, altura in [(1440, 900), (768, 1024), (390, 844)]:
                pagina = navegador.new_page(viewport={"width": largura, "height": altura}, locale="pt-BR")
                pagina.on("pageerror", lambda erro: erros.append(str(erro)))
                pagina.set_default_timeout(6000)

                def revisar(tela):
                    pagina.evaluate("document.fonts.ready")
                    pagina.screenshot(path=pasta / f"{largura}-{tela}.png", full_page=True, animations="disabled")
                    self.assertTrue(pagina.evaluate("document.documentElement.scrollWidth <= innerWidth"), tela)

                def abrir(caminho):
                    pagina.goto(self.live_server_url + caminho)

                def entrar(perfil, login):
                    abrir("/entrar/" + perfil + "/")
                    pagina.fill("#id_usuario", login)
                    pagina.fill("#id_senha", senha)
                    pagina.click("button.primario")
                    pagina.wait_for_url("**/inicio/")

                abrir("/")
                revisar("acesso")
                abrir("/cadastro/")
                revisar("cadastro")
                entrar("professor", "prof.demo")
                revisar("inicio")
                pagina.click("text=Ver detalhes")
                pagina.wait_for_selector("#detalhe[open]")
                self.assertIn("Modelagem", pagina.inner_text("#detalhe"))
                pagina.keyboard.press("Escape")
                for tema in ["claro", "escuro"]:
                    abrir("/agenda/?data=" + dia)
                    if tema == "escuro":
                        pagina.click("button[data-tema]")
                    pagina.wait_for_selector(".fc-event")
                    self.assertEqual(pagina.locator(".fc-event").count(), 90)
                    self.assertEqual(pagina.locator("html").get_attribute("data-tema"), tema)
                    revisar("agenda-" + tema)
                    limite = pagina.locator("#agenda").bounding_box()
                    dia_visivel = pagina.locator(".fc-col-header-cell.escolhido").bounding_box()
                    self.assertLessEqual(dia_visivel["x"] + dia_visivel["width"], limite["x"] + limite["width"] + 1)
                    hora = pagina.locator(".fc-timegrid-slot-label").first.bounding_box()
                    self.assertGreaterEqual(hora["x"], limite["x"] - 1)
                    self.assertTrue(pagina.locator(".fc-timegrid-slot-label").first.evaluate(
                        """el => {
                            const pos = el.getBoundingClientRect()
                            return el.contains(document.elementFromPoint(pos.x + 15, pos.y + 12))
                        }"""
                    ))
                    item = pagina.locator(".fc-event.bloqueado").first
                    item.focus()
                    pagina.keyboard.press("Enter")
                    pagina.wait_for_selector("#detalhe[open]")
                    self.assertIn("Manutenção", pagina.inner_text("#detalhe"))
                    revisar("detalhe-" + tema)
                    pagina.keyboard.press("Escape")
                    pagina.select_option("#id_turno", "noite")
                    pagina.click("text=Filtrar")
                    pagina.wait_for_selector(".fc-event")
                    self.assertEqual(pagina.locator(".fc-event").count(), 24)
                    abrir("/laboratorios/")
                    revisar("labs-" + tema)
                if largura <= 850:
                    pagina.click("header [data-menu]")
                pagina.click("text=Sair da conta")
                entrar("coordenador", "coord.demo")
                revisar("coordenacao")
                abrir("/laboratorios/")
                pagina.locator("text=Desativar").first.click()
                pagina.click("text=Confirmar desativação")
                pagina.wait_for_selector("#confirmar[open]")
                pagina.keyboard.press("Escape")
                self.assertFalse(pagina.is_visible("#confirmar"))
                pagina.close()
            navegador.close()
        self.assertEqual(erros, [])
