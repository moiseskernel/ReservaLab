from datetime import timedelta
from concurrent.futures import ThreadPoolExecutor
from hashlib import sha256
from threading import Barrier
from urllib.parse import parse_qs, urlparse

from django.db import connections
from django.test import Client, TestCase, TransactionTestCase, override_settings
from django.urls import reverse
from django.utils import timezone

from notificacoes.models import Notificacao
from notificacoes.servicos import destino_notificacao
from reservas.models import Reserva
from reservas.test_avulsas import Cenario
from usuarios.models import Disciplina, PedidoDisciplina, PedidoRecuperacaoSenha, Usuario, Vinculo


@override_settings(ROOT_URLCONF="verificacoes.urls_pb24", DOMINIO_EMAIL="campus.example", DEMONSTRACAO=True)
class GestaoProfessor(Cenario, TestCase):
    def test_busca_detalhe_e_desativacao_preservam_historico_e_aviso(self):
        pedido = self.pedir(self.item())
        professor = self.prof
        self.client.force_login(self.coord)
        lista = self.client.get(reverse("central_cadastros"), {"q": professor.nome_completo, "status": "ativa"})
        self.assertContains(lista, professor.username)
        detalhes = self.client.get(reverse("central_professor", args=[professor.pk]))
        self.assertContains(detalhes, professor.email)
        desativacao = self.client.get(reverse("desativar_professor", args=[professor.pk]))
        self.assertContains(desativacao, pedido.reservas.first().nome_laboratorio)
        resposta = self.client.post(reverse("desativar_professor", args=[professor.pk]), {
            "previa": desativacao.context["previa"], "motivo": "Encerramento de vínculo acadêmico",
        })
        self.assertRedirects(resposta, reverse("central_professor", args=[professor.pk]))
        professor.refresh_from_db()
        pedido.refresh_from_db()
        self.assertEqual(professor.status, Usuario.Status.DESATIVADA)
        self.assertEqual(professor.motivo_desativacao, "Encerramento de vínculo acadêmico")
        self.assertTrue(professor.desativado_em)
        bloco = pedido.reservas.get()
        self.assertEqual(bloco.status, Reserva.Status.CANCELADO)
        self.assertTrue(bloco.cancelada_em)
        self.assertEqual(bloco.motivo_cancelamento, "Desativação da conta")
        self.assertEqual(pedido.nome_professor, professor.nome_completo)
        aviso = Notificacao.objects.get(destinatario=professor, evento="conta_desativada")
        self.assertEqual(aviso.evento, "conta_desativada")

    def test_desativacao_requer_previa_atualizada_e_professor_nao_pode_gerir_contas(self):
        pedido = self.pedir(self.item())
        self.client.force_login(self.coord)
        url = reverse("desativar_professor", args=[self.prof.pk])
        previa = self.client.get(url).context["previa"]
        self.pedir(self.item(hora=9))
        resposta = self.client.post(url, {"previa": previa, "motivo": "Afastamento"})
        self.assertContains(resposta, "O impacto mudou")
        self.prof.refresh_from_db()
        self.assertEqual(self.prof.status, Usuario.Status.ATIVA)
        self.assertEqual(pedido.reservas.get().status, Reserva.Status.PENDENTE)

        self.client.force_login(self.prof)
        rotas = [
            ("central_cadastros", "get"), ("central_professor", "get"),
            ("desativar_professor", "get"), ("desativar_disciplina", "post"),
        ]
        for nome, metodo in rotas:
            url = reverse(nome, args=[self.outro.pk if nome in {"central_professor", "desativar_professor"}
                                      else self.disciplina.pk] if nome != "central_cadastros" else [])
            resposta = getattr(self.client, metodo)(url, {} if metodo == "post" else {})
            self.assertEqual(resposta.status_code, 403)

    def test_desativar_disciplina_impede_reservas_futuras(self):
        disciplina = self.prof.disciplinas_validas.first()
        self.pedir(self.item())
        self.client.force_login(self.coord)
        resposta = self.client.post(reverse("desativar_disciplina", args=[disciplina.pk]))
        self.assertRedirects(resposta, reverse("disciplinas"))
        disciplina.refresh_from_db()
        self.assertTrue(disciplina.ativo)

    def test_ativacao_exige_disciplina_aprovada(self):
        disciplina = Disciplina.objects.create(nome="Eletrônica", codigo="PB27-01")
        professor = Usuario.objects.create_user(
            "pendente.pb27", email="pendente@campus.example", nome_completo="Docente Pendente",
            status=Usuario.Status.PENDENTE, password="Senha-Ficticia-PB27!",
        )
        vinculo = Vinculo.objects.create(usuario=professor, disciplina=disciplina)
        self.client.force_login(self.coord)
        url = reverse("analisar", args=[professor.pk])
        recusas = {"decisao": "ativa", f"disciplina_{vinculo.pk}": "recusado"}
        resposta = self.client.post(url, recusas)
        self.assertEqual(resposta.status_code, 200)
        self.assertContains(resposta, "Aprove ao menos uma disciplina")
        professor.refresh_from_db()
        self.assertEqual(professor.status, Usuario.Status.PENDENTE)
        aprovacao = {"decisao": "ativa", f"disciplina_{vinculo.pk}": "aprovado"}
        self.assertRedirects(self.client.post(url, aprovacao), reverse("cadastros"))
        professor.refresh_from_db()
        self.assertEqual(professor.status, Usuario.Status.ATIVA)
        self.assertTrue(professor.disciplinas_validas.exists())

    def test_pedidos_de_disciplina_mantem_historico_separado_do_vinculo(self):
        disciplina_nova = Disciplina.objects.create(nome="Automação", codigo="PB27-02")
        disciplina_atual = Disciplina.objects.create(nome="Arquitetura", codigo="PB27-03")
        Vinculo.objects.create(
            usuario=self.prof, disciplina=disciplina_atual, status=Vinculo.Status.APROVADO,
        )
        self.client.force_login(self.prof)
        inclusao = self.client.post(reverse("pedir_disciplina"), {
            "tipo": PedidoDisciplina.Tipo.INCLUSAO, "disciplina": disciplina_nova.pk,
        })
        self.assertRedirects(inclusao, reverse("perfil"))
        pedido_inclusao = PedidoDisciplina.objects.get(professor=self.prof, disciplina=disciplina_nova)
        self.client.post(reverse("pedir_disciplina"), {
            "tipo": PedidoDisciplina.Tipo.RETIRADA, "disciplina": disciplina_atual.pk,
        })
        pedido_retirada = PedidoDisciplina.objects.get(professor=self.prof, disciplina=disciplina_atual)

        self.client.force_login(self.coord)
        resposta = self.client.post(reverse("analisar_pedido_disciplina", args=[pedido_inclusao.pk]), {
            "status": PedidoDisciplina.Status.APROVADO,
        })
        self.assertRedirects(resposta, reverse("disciplinas"))
        self.client.post(reverse("analisar_pedido_disciplina", args=[pedido_retirada.pk]), {
            "status": PedidoDisciplina.Status.APROVADO,
        })
        pedido_inclusao.refresh_from_db()
        pedido_retirada.refresh_from_db()
        vinculo_novo = Vinculo.objects.get(usuario=self.prof, disciplina=disciplina_nova)
        vinculo_antigo = Vinculo.objects.get(usuario=self.prof, disciplina=disciplina_atual)
        self.assertEqual(pedido_inclusao.status, PedidoDisciplina.Status.APROVADO)
        self.assertEqual(pedido_retirada.status, PedidoDisciplina.Status.APROVADO)
        self.assertEqual(vinculo_novo.status, Vinculo.Status.APROVADO)
        self.assertEqual(vinculo_antigo.status, Vinculo.Status.RETIRADO)
        self.assertTrue(vinculo_antigo.retirado_em)
        self.assertEqual(PedidoDisciplina.objects.filter(professor=self.prof).count(), 2)
        avisos = Notificacao.objects.filter(destinatario=self.prof, evento="pedido_disciplina_decidido")
        self.assertEqual(avisos.count(), 2)
        self.assertTrue(all(destino_notificacao(aviso) == reverse("inicio") for aviso in avisos))

    def test_retirada_e_bloqueada_enquanto_houver_reservas_futuras(self):
        disciplina = self.prof.disciplinas_validas.first()
        self.pedir(self.item())
        pedido = PedidoDisciplina.objects.create(
            professor=self.prof, disciplina=disciplina, tipo=PedidoDisciplina.Tipo.RETIRADA,
        )
        self.client.force_login(self.coord)
        resposta = self.client.post(reverse("analisar_pedido_disciplina", args=[pedido.pk]), {
            "status": PedidoDisciplina.Status.APROVADO,
        })
        self.assertEqual(resposta.status_code, 200)
        self.assertContains(resposta, "Há reservas futuras vinculadas")
        pedido.refresh_from_db()
        self.assertEqual(pedido.status, PedidoDisciplina.Status.PENDENTE)


@override_settings(ROOT_URLCONF="verificacoes.urls_pb24", DOMINIO_EMAIL="campus.example")
class PerfilESenhas(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.coord = Usuario.objects.create_user(
            "coord.pb28", email="coord.pb28@campus.example", nome_completo="Mike",
            perfil="coordenador", status="ativa", password="Senha-Ficticia-PB28!",
        )
        cls.prof = Usuario.objects.create_user(
            "prof.pb28", email="prof.pb28@campus.example", nome_completo="José Neto",
            perfil="professor", status="ativa", password="Senha-Ficticia-PB28!",
        )

    def test_perfil_exige_senha_atual_e_dominio_institucional_para_email(self):
        self.client.force_login(self.prof)
        url = reverse("perfil")
        dados = {"nome_completo": "José Neto Atualizado", "email": self.prof.email, "senha_atual": ""}
        self.assertRedirects(self.client.post(url, dados), url)
        dados["email"] = "novo@example.org"
        resposta = self.client.post(url, dados)
        self.assertContains(resposta, "Use o domínio institucional indicado")
        dados["email"] = "novo@campus.example"
        resposta = self.client.post(url, dados)
        self.assertContains(resposta, "Informe a senha atual")
        dados["senha_atual"] = "Senha-Ficticia-PB28!"
        self.assertRedirects(self.client.post(url, dados), url)
        self.prof.refresh_from_db()
        self.assertEqual(self.prof.email, "novo@campus.example")
        self.assertEqual(self.prof.nome_completo, "José Neto Atualizado")

    def test_troca_de_senha_verifica_senha_atual_e_preserva_sessao(self):
        self.client.force_login(self.prof)
        url = reverse("alterar_senha")
        falha = self.client.post(url, {
            "old_password": "incorreta", "new_password1": "Nova-Senha-Forte-2026!",
            "new_password2": "Nova-Senha-Forte-2026!",
        })
        self.assertEqual(falha.status_code, 200)
        resposta = self.client.post(url, {
            "old_password": "Senha-Ficticia-PB28!", "new_password1": "Nova-Senha-Forte-2026!",
            "new_password2": "Nova-Senha-Forte-2026!",
        })
        self.assertRedirects(resposta, reverse("perfil"))
        self.prof.refresh_from_db()
        self.assertTrue(self.prof.check_password("Nova-Senha-Forte-2026!"))
        self.assertEqual(self.client.get(reverse("perfil")).status_code, 200)

    def test_recuperacao_autorizada_expira_e_consumida_uma_vez(self):
        resposta = self.client.post(reverse("solicitar_recuperacao"), {
            "usuario": self.prof.username, "email": self.prof.email,
        })
        self.assertContains(resposta, "Se os dados corresponderem")
        pedido = PedidoRecuperacaoSenha.objects.get(professor=self.prof)
        aviso_coord = Notificacao.objects.get(destinatario=self.coord, evento="recuperacao_solicitada")
        self.assertEqual(destino_notificacao(aviso_coord), reverse("central_senhas"))

        self.client.force_login(self.coord)
        autorizado = self.client.post(reverse("autorizar_recuperacao", args=[pedido.pk]))
        self.assertEqual(autorizado.status_code, 200)
        self.assertEqual(autorizado["Cache-Control"], "no-store")
        url = autorizado.context["link_temporario"]
        token = parse_qs(urlparse(url).query)["token"][0]
        pedido.refresh_from_db()
        self.assertNotEqual(pedido.token_hash, token)
        self.assertEqual(pedido.expira_em - pedido.autorizado_em, timedelta(minutes=30))
        redefinir_url = reverse("redefinir_senha")
        self.assertEqual(self.client.get(redefinir_url, {"token": token}).status_code, 200)
        novos_dados = {
            "token": token, "new_password1": "Outra-Senha-Forte-2026!",
            "new_password2": "Outra-Senha-Forte-2026!",
        }
        redefinido = self.client.post(redefinir_url, novos_dados)
        self.assertEqual(redefinido.status_code, 302)
        self.assertEqual(redefinido["Location"], reverse("acesso"))
        self.prof.refresh_from_db()
        pedido.refresh_from_db()
        self.assertTrue(self.prof.check_password("Outra-Senha-Forte-2026!"))
        self.assertEqual(pedido.status, PedidoRecuperacaoSenha.Status.USADO)
        self.assertFalse(pedido.token_hash)
        self.assertEqual(self.client.post(redefinir_url, novos_dados).status_code, 410)
        aviso_prof = Notificacao.objects.get(destinatario=self.prof, evento="senha_redefinida")
        self.assertEqual(destino_notificacao(aviso_prof), reverse("inicio"))

    def test_resposta_de_recuperacao_nao_revela_existencia_da_conta(self):
        existente = self.client.post(reverse("solicitar_recuperacao"), {
            "usuario": self.prof.username, "email": self.prof.email,
        })
        inexistente = self.client.post(reverse("solicitar_recuperacao"), {
            "usuario": "nao-existe", "email": "inexistente@campus.example",
        })
        self.assertEqual(existente.content, inexistente.content)
        self.assertEqual(PedidoRecuperacaoSenha.objects.count(), 1)


@override_settings(ROOT_URLCONF="verificacoes.urls_pb24", DOMINIO_EMAIL="campus.example")
class CorridaTokenRecuperacao(TransactionTestCase):
    def test_link_temporario_so_permite_uma_redefinicao_concorrente(self):
        professor = Usuario.objects.create_user(
            "prof.corrida", email="corrida@campus.example", nome_completo="Professora Corrida",
            perfil=Usuario.Perfil.PROFESSOR, status=Usuario.Status.ATIVA,
            password="Senha-Ficticia-Corrida!",
        )
        token = "token-ficticio-de-uso-unico"
        pedido = PedidoRecuperacaoSenha.objects.create(
            professor=professor, status=PedidoRecuperacaoSenha.Status.AUTORIZADO,
            autorizado_em=timezone.now(), expira_em=timezone.now() + timedelta(minutes=30),
            token_hash=sha256(token.encode("utf-8")).hexdigest(),
        )
        barreira = Barrier(2)

        def consumir(_):
            cliente = Client()
            barreira.wait(timeout=10)
            try:
                resposta = cliente.post(reverse("redefinir_senha"), {
                    "token": token, "new_password1": "Corrida-Senha-Nova-2026!",
                    "new_password2": "Corrida-Senha-Nova-2026!",
                })
                return resposta.status_code
            finally:
                connections.close_all()

        with ThreadPoolExecutor(max_workers=2) as executor:
            estados = list(executor.map(consumir, range(2)))
        self.assertEqual(estados.count(302), 1)
        self.assertEqual(sum(estado in (404, 410) for estado in estados), 1)
        pedido.refresh_from_db()
        self.assertEqual(pedido.status, PedidoRecuperacaoSenha.Status.USADO)
        self.assertFalse(pedido.token_hash)
        professor.refresh_from_db()
        self.assertTrue(professor.check_password("Corrida-Senha-Nova-2026!"))
