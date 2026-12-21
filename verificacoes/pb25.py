from datetime import timedelta

from django.contrib.staticfiles.testing import StaticLiveServerTestCase
from django.test import override_settings
from django.utils import timezone
from playwright.sync_api import sync_playwright

from notificacoes.models import Notificacao
from reservas.eventos import entregar_pendentes
from reservas.models import EventoReserva, Ocupacao, Reserva
from reservas.test_avulsas import Cenario


@override_settings(DEMONSTRACAO=True, ROOT_URLCONF="verificacoes.urls_pb24")
class FluxoPB25(Cenario, StaticLiveServerTestCase):
    host = "127.0.0.1"

    def test_pedido_parcial_notificacao_leitura_e_reprocessamento_no_chromium(self):
        senha = "Senha-Ficticia-PB25-2026!"
        for usuario in (self.prof, self.coord):
            usuario.set_password(senha)
            usuario.save(update_fields=["password"])
        data = (timezone.localdate() + timedelta(days=8)).isoformat()
        if timezone.localdate().weekday() == 6:
            data = (timezone.localdate() + timedelta(days=9)).isoformat()

        with sync_playwright() as motor:
            navegador = motor.chromium.launch(headless=True)
            pagina = navegador.new_page(viewport={"width": 390, "height": 844}, locale="pt-BR")
            pagina.set_default_timeout(8000)

            pagina.goto(self.live_server_url + "/entrar/professor/")
            pagina.fill("#id_usuario", self.prof.username)
            pagina.fill("#id_senha", senha)
            pagina.locator("form.campos button.primario").click()
            pagina.wait_for_url("**/inicio/")

            pagina.goto(self.live_server_url + "/reservas/nova/")
            pagina.locator("[data-avancar]").first.click()
            pagina.locator("#id_grade-0-laboratorio").select_option(str(self.labs[0].pk))
            pagina.locator("#id_grade-0-data").fill(data)
            pagina.locator('[name="grade-0-horas"][value="8"]').check()
            pagina.locator('[name="grade-0-horas"][value="9"]').check()
            pagina.locator(".etapa").nth(1).locator("[data-avancar]").click()
            pagina.wait_for_function("document.querySelectorAll('.etapa')[2].hidden === false")
            pagina.locator("#id_disciplina").select_option(str(self.disciplina.pk))
            pagina.locator("#id_turma").fill("Turma PB25")
            pagina.locator("#id_descricao_atividade").fill("Teste integrado fictício")
            pagina.locator("#pedido button[type=submit]").click()
            pagina.wait_for_url("**/reservas/minhas/")

            coordenador = navegador.new_page(viewport={"width": 1440, "height": 900}, locale="pt-BR")
            coordenador.set_default_timeout(8000)
            coordenador.goto(self.live_server_url + "/entrar/coordenador/")
            coordenador.fill("#id_usuario", self.coord.username)
            coordenador.fill("#id_senha", senha)
            coordenador.locator("form.campos button.primario").click()
            coordenador.wait_for_url("**/inicio/")
            coordenador.locator(".sino-notificacoes summary").click()
            self.assertTrue(coordenador.locator(".painel-notificacoes").is_visible())
            coordenador.locator(".painel-notificacoes .link-notificacao").first.click()
            coordenador.wait_for_url("**/central/reservas/")
            coordenador.locator("#id_professor").fill(self.prof.nome_completo)
            coordenador.locator(".filtros button").click()
            decisoes = coordenador.locator("#decisoes select")
            self.assertEqual(decisoes.count(), 2)
            id_aprovar = decisoes.nth(0).get_attribute("id")
            id_recusar = decisoes.nth(1).get_attribute("id")
            pk_recusar = id_recusar.removeprefix("decisao_")
            coordenador.locator(f"#{id_aprovar}").select_option("aprovado")
            coordenador.locator(f"#{id_recusar}").select_option("recusado")
            coordenador.locator(f"#motivo_{pk_recusar}").fill("Conflito de laboratório")
            coordenador.locator("#decisoes button.primario").click()
            coordenador.locator("#confirmar").wait_for(state="visible")
            coordenador.locator('#confirmar button[value="sim"]').click()
            coordenador.wait_for_load_state("networkidle")

            pagina.goto(self.live_server_url + "/inicio/")
            contador = pagina.locator(".contador-notificacoes")
            self.assertEqual(contador.inner_text(), "1")
            pagina.locator(".sino-notificacoes summary").click()
            self.assertTrue(pagina.locator(".painel-notificacoes").is_visible())
            self.assertLessEqual(
                pagina.evaluate("document.documentElement.scrollWidth"),
                pagina.evaluate("window.innerWidth"),
            )
            estilos = pagina.locator(".contador-notificacoes").evaluate(
                "el => ({fg: getComputedStyle(el).color, bg: getComputedStyle(el).backgroundColor})",
            )
            self.assertEqual(estilos["bg"], "rgb(185, 28, 28)")
            pagina.locator(".painel-notificacoes .link-notificacao").filter(
                has_text="Conflito de laboratório",
            ).click()
            pagina.wait_for_url("**/reservas/minhas/")
            pagina.goto(self.live_server_url + "/reservas/minhas/?aba=historico")
            self.assertIn("Conflito de laboratório", pagina.locator("body").inner_text())

            pagina.goto(self.live_server_url + "/inicio/")
            for tema in ("claro", "escuro"):
                if pagina.locator("html").get_attribute("data-tema") != tema:
                    pagina.locator("button[data-tema]").click()
                self.assertEqual(pagina.locator("html").get_attribute("data-tema"), tema)
                pagina.locator(".sino-notificacoes summary").click()
                self.assertTrue(pagina.locator(".painel-notificacoes").is_visible())
                if tema == "escuro":
                    estilos = pagina.locator(".contador-notificacoes").evaluate(
                        "el => ({fg: getComputedStyle(el).color, bg: getComputedStyle(el).backgroundColor})",
                    )
                    self.assertEqual(estilos["bg"], "rgb(254, 202, 202)")
                    self.assertEqual(estilos["fg"], "rgb(69, 10, 10)")
                self.assertLessEqual(
                    pagina.evaluate("document.documentElement.scrollWidth"),
                    pagina.evaluate("window.innerWidth"),
                )
                pagina.locator(".sino-notificacoes summary").click()
            pagina.locator(".sino-notificacoes summary").click()
            pagina.get_by_role("button", name="Marcar como lida").click()
            pagina.wait_for_load_state("networkidle")
            coordenador.close()
            navegador.close()

        pedido = Reserva.objects.filter(
            solicitacao__usuario=self.prof, data=data, solicitacao__turma="Turma PB25",
        ).order_by("pk").first().solicitacao
        blocos = list(pedido.reservas.order_by("hora_inicio"))
        self.assertEqual(len(blocos), 2)
        self.assertEqual(blocos[0].status, Reserva.Status.APROVADO)
        self.assertEqual(blocos[1].status, Reserva.Status.RECUSADO)
        self.assertTrue(Ocupacao.objects.filter(reserva=blocos[0]).exists())
        self.assertFalse(Ocupacao.objects.filter(reserva=blocos[1]).exists())
        self.assertEqual(blocos[1].motivo_recusa, "Conflito de laboratório")
        self.assertEqual(pedido.estado, "Parcialmente aprovado")
        evento_inicial = EventoReserva.objects.get(solicitacao=pedido, evento="solicitacao")
        aviso_inicial = Notificacao.objects.get(chave_ocorrencia=f"reserva:{evento_inicial.pk}")
        self.assertEqual(aviso_inicial.destinatario, self.coord)
        evento_decisao = EventoReserva.objects.get(solicitacao=pedido, evento="decisao")
        aviso = Notificacao.objects.get(chave_ocorrencia=f"reserva:{evento_decisao.pk}")
        self.assertEqual(aviso.destinatario, self.prof)
        self.assertIn("Conflito de laboratório", aviso.mensagem)
        self.assertIsNotNone(aviso.lida_em)
        EventoReserva.objects.filter(pk=evento_decisao.pk).update(entregue_em=None)
        self.assertEqual(entregar_pendentes(), 1)
        aviso_reprocessado = Notificacao.objects.get(chave_ocorrencia=f"reserva:{evento_decisao.pk}")
        self.assertEqual(aviso_reprocessado.pk, aviso.pk)
        self.assertIsNotNone(aviso_reprocessado.lida_em)
        self.assertEqual(Notificacao.objects.filter(chave_ocorrencia=f"reserva:{evento_decisao.pk}").count(), 1)
