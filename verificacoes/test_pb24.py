from django.test import Client, TestCase, override_settings
from django.urls import reverse
from django.contrib.staticfiles.testing import StaticLiveServerTestCase
from playwright.sync_api import sync_playwright

from usuarios.models import Disciplina, Usuario


@override_settings(ROOT_URLCONF="verificacoes.urls_pb24")
class CentralCoordenacao(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.coord = Usuario.objects.create_user(
            "coord.pb24", email="coord.pb24@campus.example", nome_completo="Mike",
            perfil="coordenador", status="ativa", password="Senha-Ficticia-PB24!",
        )
        cls.prof = Usuario.objects.create_user(
            "prof.pb24", email="prof.pb24@campus.example", nome_completo="José Neto",
            perfil="professor", status="ativa", password="Senha-Ficticia-PB24!",
        )

    def test_abas_centrais_exigem_coordenacao_e_preservam_conteudo(self):
        Disciplina.objects.create(nome="Redes de computadores", codigo="PB24-01")
        self.client.force_login(self.coord)
        for nome, texto in [
            ("central_cadastros", "Cadastros de professores"),
            ("central_disciplinas", "Redes de computadores"),
            ("central_senhas", "Recuperação de senha"),
        ]:
            resposta = self.client.get(reverse(nome))
            self.assertEqual(resposta.status_code, 200)
            self.assertContains(resposta, "Central de solicitações")
            self.assertContains(resposta, texto)
            self.assertEqual(resposta.context["aba_ativa"], nome.removeprefix("central_"))
        resposta = self.client.post(reverse("central_disciplinas"), {
            "nome": "Sistemas operacionais", "codigo": "PB24-02",
        })
        self.assertRedirects(resposta, reverse("central_disciplinas"))
        self.assertTrue(Disciplina.objects.filter(codigo="PB24-02").exists())

        self.client.force_login(self.prof)
        for nome in ("central_cadastros", "central_disciplinas", "central_senhas"):
            self.assertEqual(self.client.get(reverse(nome)).status_code, 403)
            self.assertEqual(self.client.post(reverse(nome), {}).status_code, 403)


@override_settings(ROOT_URLCONF="verificacoes.urls_pb24")
class PreferenciaTema(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.prof = Usuario.objects.create_user(
            "prof.tema", email="prof.tema@campus.example", nome_completo="Professora Tema",
            perfil="professor", status="ativa", password="Senha-Ficticia-Tema!",
        )

    def test_tema_persistido_e_valores_invalidos_rejeitados(self):
        self.client.force_login(self.prof)
        pagina = self.client.get(reverse("inicio"))
        self.assertContains(pagina, 'data-tema="claro"')
        resposta = self.client.post(reverse("preferencia_tema"), {"tema": "escuro"})
        self.assertEqual(resposta.status_code, 200)
        self.assertEqual(resposta.json(), {"tema": "escuro"})
        self.prof.refresh_from_db()
        self.assertEqual(self.prof.tema, "escuro")
        self.assertEqual(self.client.post(reverse("preferencia_tema"), {"tema": "sistema"}).status_code, 400)
        self.assertEqual(self.client.get(reverse("inicio")).context["user"].tema, "escuro")

    def test_troca_de_tema_exige_sessao_autenticada_e_csrf(self):
        self.assertEqual(self.client.post(reverse("preferencia_tema"), {"tema": "escuro"}).status_code, 302)
        cliente = Client(enforce_csrf_checks=True)
        cliente.force_login(self.prof)
        pagina = cliente.get(reverse("inicio"))
        self.assertContains(pagina, 'data-tema-autenticado="true"')
        resposta = cliente.post(reverse("preferencia_tema"), {"tema": "escuro"})
        self.assertEqual(resposta.status_code, 403)
        token = cliente.cookies["csrftoken"].value
        resposta = cliente.post(reverse("preferencia_tema"), {"tema": "escuro"}, HTTP_X_CSRFTOKEN=token)
        self.assertEqual(resposta.status_code, 200)


@override_settings(ROOT_URLCONF="verificacoes.urls_pb24")
class TemaNoChromium(StaticLiveServerTestCase):
    host = "127.0.0.1"

    def setUp(self):
        self.prof = Usuario.objects.create_user(
            "prof.tema.browser", email="tema.browser@campus.example",
            nome_completo="Professora Tema", perfil="professor", status="ativa",
            password="Senha-Ficticia-Tema!",
        )

    def test_preferencia_permanece_apos_novo_login(self):
        with sync_playwright() as motor:
            navegador = motor.chromium.launch(headless=True)
            primeira = navegador.new_page(viewport={"width": 390, "height": 844})
            primeira.set_default_timeout(6000)
            resposta_login = primeira.goto(self.live_server_url + "/entrar/professor/")
            self.assertEqual(
                primeira.locator("#id_usuario").count(), 1,
                f"URL={primeira.url}; status={resposta_login.status if resposta_login else None}; "
                f"tela={primeira.locator('body').inner_text()}; "
                f"resposta={resposta_login.text()[:500] if resposta_login else 'vazia'}",
            )
            primeira.fill("#id_usuario", self.prof.username)
            primeira.fill("#id_senha", "Senha-Ficticia-Tema!")
            primeira.locator("form.campos button.primario").click()
            primeira.wait_for_url("**/inicio/")
            with primeira.expect_response(
                lambda resposta: resposta.url.endswith("/preferencias/tema/") and resposta.request.method == "POST",
            ) as resposta_tema:
                primeira.locator("button[data-tema]").click()
            self.assertEqual(resposta_tema.value.status, 200)
            primeira.wait_for_function("document.documentElement.dataset.tema === 'escuro'")

            segunda = navegador.new_page(viewport={"width": 1440, "height": 900})
            segunda.goto(self.live_server_url + "/entrar/professor/")
            segunda.fill("#id_usuario", self.prof.username)
            segunda.fill("#id_senha", "Senha-Ficticia-Tema!")
            segunda.locator("form.campos button.primario").click()
            segunda.wait_for_url("**/inicio/")
            self.assertEqual(segunda.locator("html").get_attribute("data-tema"), "escuro")
            navegador.close()
