from datetime import timedelta
from pathlib import Path
from secrets import token_urlsafe

from django.contrib.staticfiles.testing import StaticLiveServerTestCase
from django.core.management import call_command
from django.test import override_settings
from django.utils import timezone
from playwright.sync_api import sync_playwright

from reservas.models import Reserva
from usuarios.models import Usuario


@override_settings(DEMONSTRACAO=True)
class FluxoAvulso(StaticLiveServerTestCase):
    host = "127.0.0.1"

    def test_pedido_e_decisao(self):
        call_command("demonstracao")
        senha = token_urlsafe()
        for usuario in Usuario.objects.all():
            usuario.set_password(senha)
            usuario.save(update_fields=["password"])
        pasta = Path(".local/revisao2")
        pasta.mkdir(parents=True, exist_ok=True)
        erros = []
        with sync_playwright() as motor:
            navegador = motor.chromium.launch(channel="msedge", headless=True)
            for indice, (largura, altura) in enumerate([(390, 844), (768, 1024), (1440, 900)]):
                pagina = navegador.new_page(viewport={"width": largura, "height": altura}, locale="pt-BR")
                pagina.set_default_timeout(5500)
                pagina.on("pageerror", lambda erro: erros.append(str(erro)))

                def revisar(tela):
                    pagina.screenshot(path=pasta / f"{largura}-{tela}.png", full_page=True, animations="disabled")
                    self.assertTrue(pagina.evaluate("document.documentElement.scrollWidth <= innerWidth"), tela)
                    self.assertFalse(erros, erros)

                def entrar(perfil, nome):
                    pagina.goto(f"{self.live_server_url}/entrar/{perfil}/")
                    pagina.fill("#id_usuario", nome)
                    pagina.fill("#id_senha", senha)
                    pagina.click("button.primario")
                    pagina.wait_for_url("**/inicio/")

                dia = timezone.localdate() + timedelta(days=7 * (indice + 1))
                if dia.weekday() == 6:
                    dia += timedelta(days=1)
                entrar("professor", "prof.demo")
                pagina.goto(f"{self.live_server_url}/agenda/?data={dia}")
                pagina.locator(f'[data-inicio="{dia}T08:00:00"]').click()
                pagina.click("text=Reservar horário")
                pagina.click("text=Escolher horários")
                self.assertTrue(pagina.locator('input[value="8"][type=checkbox]').is_checked())
                pagina.check('input[value="9"][type=checkbox]')
                pagina.click("#adicionar")
                pagina.select_option("#id_grade-1-laboratorio", index=2)
                pagina.fill("#id_grade-1-data", str(dia))
                pagina.check('#selecoes .selecao:last-child input[value="8"]')
                pagina.click("text=Continuar")
                pagina.wait_for_selector("#id_justificativa_dois_labs:visible")
                pagina.locator("button[data-voltar]:visible").click()
                pagina.locator("[data-remover]").last.click()
                revisar("horarios")
                pagina.click("text=Continuar")
                pagina.select_option("#id_disciplina", index=1)
                self.assertFalse(pagina.is_visible("#id_justificativa_dois_labs"))
                pagina.fill("#id_turma", f"Turma {largura}")
                pagina.fill("#id_descricao_atividade", "Prática de modelagem")
                pagina.locator("button[data-voltar]:visible").click()
                pagina.click("text=Continuar")
                pagina.click("button[data-tema]")
                revisar("revisao")
                pagina.click("text=Enviar solicitação")
                pagina.wait_for_url("**/reservas/minhas/")
                self.assertIn(f"Turma {largura}", pagina.inner_text("main"))
                revisar("minhas")
                pagina.goto(f"{self.live_server_url}/reservas/nova/?data={dia}&hora=8")
                pagina.click("text=Escolher horários")
                pagina.select_option("#id_grade-0-laboratorio", index=1)
                pagina.click("text=Continuar")
                pagina.wait_for_selector("#contagem.errorlist")
                self.assertIn("indisponível", pagina.inner_text("#contagem"))
                pagina.context.clear_cookies()
                entrar("coordenador", "coord.demo")
                sino = pagina.locator(".sino-notificacoes")
                sino.locator("summary").focus()
                pagina.keyboard.press("Enter")
                aviso = sino.locator(".link-notificacao").first
                self.assertIn("solicitou 2 bloco", aviso.inner_text())
                self.assertEqual(aviso.get_attribute("href"), "/central/reservas/")
                revisar("sino-coordenador")
                aviso.click()
                pagina.wait_for_url("**/central/reservas/")
                pagina.goto(self.live_server_url + "/agenda/")
                pagina.click("text=Períodos e limites")
                revisar("periodos")
                pagina.click("main a.link")
                pagina.click("text=Analisar reservas")
                pagina.fill("#id_data", str(dia))
                pagina.click("text=Filtrar")
                pagina.wait_for_url("**/central/reservas/?**")
                grupo = pagina.locator("section").filter(has_text=f"Turma {largura}")
                grupo.locator("select").first.select_option("aprovado")
                grupo.locator("select").last.select_option("recusado")
                pagina.fill("#comum", "Reunião")
                revisar("central")
                pagina.click("text=Revisar decisões")
                pagina.click("#confirmar button.primario")
                pagina.wait_for_selector(".avisos")
                self.assertIn("Decisões registradas", pagina.inner_text(".avisos"))
                self.assertEqual(grupo.count(), 0)
                pagina.context.clear_cookies()
                entrar("professor", "prof.demo")
                self.assertEqual(sino.locator(".contador-notificacoes").inner_text(), "1")
                sino.locator("summary").click()
                self.assertIn("Reunião", aviso.inner_text())
                self.assertEqual(aviso.get_attribute("href"), "/reservas/minhas/")
                revisar("sino-professor")
                pagina.click("button[data-tema]")
                revisar("sino-claro")
                sino.get_by_text("Ver todas").click()
                pagina.wait_for_url("**/notificacoes/")
                lista = pagina.locator("main .lista-notificacoes")
                revisar("notificacoes")
                pagina.click("button[data-tema]")
                revisar("notificacoes-escuro")
                with pagina.expect_navigation(wait_until="domcontentloaded"):
                    lista.get_by_text("Marcar como lida").click()
                self.assertEqual(sino.locator(".contador-notificacoes").count(), 0)
                self.assertIn("Lida", lista.inner_text())
                lista.locator(".link-notificacao").first.click()
                pagina.wait_for_url("**/reservas/minhas/")
                pagina.get_by_text("Histórico", exact=True).click()
                self.assertIn("Reunião", pagina.inner_text("main"))
                pagina.close()
            navegador.close()
        self.assertFalse(erros, erros)
        self.assertEqual(Reserva.objects.filter(motivo_recusa="Reunião").count(), 3)
