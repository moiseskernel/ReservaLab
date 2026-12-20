from datetime import timedelta
from pathlib import Path
from secrets import token_urlsafe

from django.contrib.staticfiles.testing import StaticLiveServerTestCase
from django.core.management import call_command
from django.test import override_settings
from django.utils import timezone
from playwright.sync_api import sync_playwright

from usuarios.models import Usuario


@override_settings(DEMONSTRACAO=True)
class GestaoWeb(StaticLiveServerTestCase):
    host = "127.0.0.1"

    def test_fluxo(self):
        call_command("demonstracao")
        senha = token_urlsafe()
        for pessoa in Usuario.objects.all():
            pessoa.set_password(senha)
            pessoa.save(update_fields=["password"])
        pasta = Path(".local/revisao3")
        pasta.mkdir(parents=True, exist_ok=True)
        erros = []
        with sync_playwright() as motor:
            navegador = motor.chromium.launch(channel="msedge", headless=True)
            for i, largura in enumerate([390, 768, 1440]):
                p = navegador.new_page(viewport={"width": largura, "height": 900}, locale="pt-BR")
                p.set_default_timeout(6000)
                p.on("pageerror", lambda erro: erros.append(str(erro)))

                def abrir(rota):
                    p.goto(self.live_server_url + rota)

                def revisar(nome):
                    p.evaluate("document.fonts.ready")
                    p.screenshot(path=pasta / f"{largura}-{nome}.png", full_page=True, animations="disabled")
                    self.assertTrue(p.evaluate("document.documentElement.scrollWidth <= innerWidth"), nome)
                    self.assertFalse(erros, erros)

                def entrar(coordenador=False):
                    p.context.clear_cookies()
                    abrir("/entrar/coordenador/" if coordenador else "/entrar/professor/")
                    p.fill("#id_usuario", "coord.demo" if coordenador else "prof.demo")
                    p.fill("#id_senha", senha)
                    p.click("button.primario")
                    p.wait_for_url("**/inicio/")

                def confirmar():
                    with p.expect_navigation(wait_until="domcontentloaded"):
                        p.click("#confirmar button.primario")
                    p.wait_for_selector(".avisos")

                dia = timezone.localdate() + timedelta(days=7 + 21 * i)
                if dia.weekday() == 6:
                    dia += timedelta(days=1)
                entrar()
                abrir("/reservas/nova/")
                if i == 1:
                    p.click("[data-tema]")
                p.check('input[value="periodica"]')
                p.click("text=Escolher horários")
                p.fill("#id_de", str(dia))
                p.fill("#id_ate", str(dia + timedelta(days=7)))
                p.check(f'input[name=dias][value="{dia.weekday()}"]')
                p.locator("input[name=laboratorios]").first.check()
                p.check('input[name=horas][value="8"]')
                revisar("padrao")
                p.click("text=Conferir datas")
                p.select_option("#id_disciplina", index=1)
                p.fill("#id_turma", f"Curso {largura}")
                p.fill("#id_descricao_atividade", "Aula de redes")
                p.click("text=Voltar")
                p.click("text=Conferir datas")
                self.assertEqual(p.input_value("#id_turma"), f"Curso {largura}")
                revisar("revisao")
                p.click("text=Confirmar programação")
                p.wait_for_url("**/reservas/minhas/")
                entrar(True)
                abrir("/central/reservas/")
                grupo = p.locator("section").filter(has_text=f"Curso {largura}")
                grupo.locator("a.link").click()
                p.locator("input[name=originais]").first.check()
                p.fill("#id_de", str(dia))
                p.fill("#id_ate", str(dia))
                p.check(f'input[name=dias][value="{dia.weekday()}"]')
                p.locator("input[name=laboratorios]").nth(1).check()
                p.check('input[name=horas][value="10"]')
                p.click("text=Conferir datas")
                p.fill("#id_motivo", "Troca de sala")
                revisar("propor")
                p.click("text=Enviar contraproposta")
                p.wait_for_url("**/central/reservas/")
                entrar()
                abrir("/reservas/minhas/")
                revisar("resposta")
                p.click("text=Aceitar contraproposta")
                confirmar()
                grupo = p.locator("section").filter(has_text=f"Curso {largura}")
                grupo.locator("a", has_text="Editar").first.click()
                p.fill("#id_turma", "Turma alterada")
                revisar("editar")
                p.click("text=Salvar alterações")
                confirmar()
                p.locator("section").filter(has_text="Turma alterada").locator("a", has_text="Cancelar").click()
                p.click("text=Programação futura")
                revisar("cancelar")
                p.click("text=Confirmar cancelamento")
                confirmar()
                self.assertIn("2 bloco", p.inner_text(".avisos"))
                entrar(True)
                abrir("/laboratorios/")
                p.locator("text=Bloqueios").first.click()
                p.fill("#id_data", str(dia))
                p.select_option("#id_inicio", "8")
                p.select_option("#id_fim", "10")
                p.fill("#id_motivo", "Pintura")
                p.click("text=Ver impacto")
                revisar("impacto")
                p.click("text=Confirmar bloqueio")
                confirmar()
                self.assertIn("2 horário", p.inner_text(".avisos"))
                p.locator("details summary").last.click()
                p.locator("details[open] input[name=motivo]").fill("Serviço concluído")
                p.locator("details[open] button").click()
                confirmar()
                self.assertIn("desbloqueado", p.inner_text(".avisos"))
                p.close()
            navegador.close()
