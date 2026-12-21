from secrets import token_urlsafe

from django.db import transaction
from django.test import Client, TestCase, override_settings
from django.urls import reverse

from reservas.models import Solicitacao
from usuarios.models import Disciplina, Usuario, Vinculo

from .models import Notificacao
from .servicos import criar_notificacao, destino_notificacao


@override_settings(ROOT_URLCONF="notificacoes.test_urls", DOMINIO_EMAIL="campus.example")
class Notificacoes(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.coordenador = Usuario.objects.create_user(
            "coord.notif", email="coord@campus.example", nome_completo="Coordenação",
            perfil="coordenador", status="ativa", password=token_urlsafe(),
        )
        cls.professor = Usuario.objects.create_user(
            "prof.notif", email="prof@campus.example", nome_completo="Professora Teste",
            perfil="professor", status="ativa", password=token_urlsafe(),
        )
        cls.outro = Usuario.objects.create_user(
            "outro.notif", email="outro@campus.example", nome_completo="Outro Professor",
            perfil="professor", status="ativa", password=token_urlsafe(),
        )

    def criar(self, destinatario=None, chave="reserva:1", referencia="solicitacao:9"):
        return criar_notificacao(
            destinatario=destinatario or self.professor,
            evento="decisao", titulo="Solicitação #9", mensagem="Decisão registrada.",
            referencia=referencia, chave_ocorrencia=chave,
        )

    def test_chave_idempotente_por_destinatario(self):
        primeira = self.criar()
        repetida = self.criar()
        outra = self.criar(destinatario=self.coordenador)
        self.assertEqual(primeira.pk, repetida.pk)
        self.assertNotEqual(primeira.pk, outra.pk)
        self.assertEqual(Notificacao.objects.count(), 2)

    def test_notificacao_participa_da_transacao_externa(self):
        try:
            with transaction.atomic():
                self.criar(chave="reserva:rollback")
                raise RuntimeError("reverter operação de domínio")
        except RuntimeError:
            pass
        self.assertFalse(Notificacao.objects.filter(chave_ocorrencia="reserva:rollback").exists())

    def test_destino_contextual_respeita_papel(self):
        disciplina = Disciplina.objects.create(nome="Redes", codigo="NOTIF-02")
        propria = Solicitacao.objects.create(
            usuario=self.coordenador, disciplina=disciplina, turma="COORD-1",
            descricao_atividade="Aula própria",
        )
        alheia = Solicitacao.objects.create(
            usuario=self.professor, disciplina=disciplina, turma="PROF-1",
            descricao_atividade="Aula de docente",
        )
        aviso_professor = self.criar(referencia=f"solicitacao:{alheia.pk}")
        aviso_coord_proprio = self.criar(
            self.coordenador, "reserva:2", f"solicitacao:{propria.pk}",
        )
        aviso_coord_alheio = self.criar(
            self.coordenador, "reserva:3", f"solicitacao:{alheia.pk}",
        )
        aviso_invalido = self.criar(chave="cadastro:invalido", referencia="https://exemplo.invalid")
        self.assertEqual(destino_notificacao(aviso_professor), reverse("minhas_reservas"))
        self.assertEqual(destino_notificacao(aviso_coord_proprio), reverse("minhas_reservas"))
        self.assertEqual(destino_notificacao(aviso_coord_alheio), reverse("central_reservas"))
        self.assertEqual(destino_notificacao(aviso_invalido), reverse("inicio"))

    def test_destinos_de_reserva_preservam_permissoes_de_papel_e_propriedade(self):
        disciplina = Disciplina.objects.create(nome="Sistemas", codigo="NOTIF-03")
        Solicitacao.objects.create(
            usuario=self.coordenador, disciplina=disciplina, turma="COORD-1",
            descricao_atividade="Reserva da coordenação",
        )
        self.client.force_login(self.coordenador)
        resposta = self.client.get(reverse("minhas_reservas"))
        self.assertEqual(resposta.status_code, 200)

        self.client.force_login(self.professor)
        self.assertEqual(self.client.get(reverse("central_reservas")).status_code, 403)

    def test_usuario_ve_somente_suas_notificacoes_e_marca_por_post(self):
        propria = self.criar()
        alheia = self.criar(destinatario=self.outro, chave="reserva:2")
        Notificacao.objects.filter(pk=alheia.pk).update(mensagem="Aviso privado de outra conta.")
        self.client.force_login(self.professor)
        url = reverse("notificacoes:lista")
        resposta = self.client.get(url)
        self.assertContains(resposta, "Decisão registrada.")
        self.assertNotContains(resposta, "Aviso privado de outra conta.")
        self.assertEqual(resposta.context["pagina"].paginator.count, 1)
        self.assertEqual(self.client.get(reverse("notificacoes:marcar_lida", args=[propria.pk])).status_code, 405)
        self.assertRedirects(
            self.client.post(reverse("notificacoes:marcar_lida", args=[propria.pk])), url,
        )
        propria.refresh_from_db()
        self.assertIsNotNone(propria.lida_em)
        self.assertEqual(
            self.client.post(reverse("notificacoes:marcar_lida", args=[alheia.pk])).status_code,
            404,
        )

    def test_rotas_exigem_login_e_csrf(self):
        url = reverse("notificacoes:lista")
        self.assertRedirects(self.client.get(url), f"/?next={url}")
        cliente = Client(enforce_csrf_checks=True)
        cliente.force_login(self.professor)
        aviso = self.criar()
        self.assertEqual(
            cliente.post(reverse("notificacoes:marcar_lida", args=[aviso.pk])).status_code, 403,
        )

    def test_cadastro_e_decisoes_de_conta_e_disciplina_geram_eventos(self):
        disciplina = Disciplina.objects.create(nome="Programação", codigo="NOTIF-01")
        senha = token_urlsafe()
        resposta = self.client.post(reverse("cadastro"), {
            "nome_completo": "Docente Nova", "username": "nova.notif",
            "email": "nova@campus.example", "password1": senha, "password2": senha,
            "disciplinas": [disciplina.pk],
        })
        self.assertEqual(resposta.status_code, 302)
        nova = Usuario.objects.get(username="nova.notif")
        aviso_coord = Notificacao.objects.get(destinatario=self.coordenador)
        self.assertEqual(aviso_coord.evento, "cadastro_criado")
        self.assertEqual(aviso_coord.referencia, f"cadastro:{nova.pk}")

        self.client.force_login(self.coordenador)
        vinculo = Vinculo.objects.get(usuario=nova, disciplina=disciplina)
        resposta = self.client.post(reverse("analisar", args=[nova.pk]), {
            "decisao": "ativa", f"disciplina_{vinculo.pk}": "aprovado", "motivo": "",
        })
        self.assertEqual(resposta.status_code, 302)
        avisos = list(Notificacao.objects.filter(destinatario=nova).order_by("evento"))
        self.assertEqual({aviso.evento for aviso in avisos}, {"cadastro_decidido", "disciplina_decidida"})
