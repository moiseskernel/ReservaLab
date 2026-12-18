from secrets import token_urlsafe

from django.test import Client, TestCase, override_settings
from django.urls import reverse

from .models import Disciplina, Usuario


@override_settings(DOMINIO_EMAIL="campus.example")
class Contas(TestCase):
    def setUp(self):
        self.coord = Usuario.objects.create_user("gestao", perfil="coordenador", status="ativa",
                                                 email="gestao@campus.example")
        self.disciplinas = [Disciplina.objects.create(nome=nome, codigo=nome)
                            for nome in ("Redes", "Web")]
        self.senha = token_urlsafe()
        self.dados = dict(username="prof", email="teste@campus.example", nome_completo="Docente Teste",
                          password1=self.senha, password2=self.senha, perfil="coordenador",
                          status="ativa", is_superuser="1", disciplinas=[d.pk for d in self.disciplinas])

    def cadastrar(self):
        resposta = self.client.post(reverse("cadastro"), self.dados)
        self.assertRedirects(resposta, "/")
        pessoa = Usuario.objects.get(username="prof")
        self.assertEqual(pessoa.status, "pendente")
        self.assertEqual(pessoa.perfil, "professor")
        self.assertFalse(pessoa.is_superuser)
        self.assertNotEqual(self.senha, pessoa.password)
        return pessoa

    def entrar(self, perfil="professor"):
        return self.client.post(reverse("entrar", args=[perfil]), {"usuario": "prof", "senha": self.senha})

    def test_dominio_e_catalogo(self):
        for campos in [{"email": "a@falso.campus.example"}, {"disciplinas": []}, {"disciplinas": [999]}]:
            resposta = self.client.post("/cadastro/", self.dados | campos)
            self.assertTrue(resposta.context["form"].errors)
        self.assertEqual(Usuario.objects.count(), 1)

    def test_cadastro_aprovacao_individual_e_login(self):
        pessoa = self.cadastrar()
        self.assertContains(self.entrar(), "Conta pendente")
        self.assertRedirects(self.client.get("/inicio/"), "/?next=/inicio/")
        self.client.force_login(self.coord)
        a, b = pessoa.vinculos.order_by("disciplina_id")
        url = reverse("analisar", args=[pessoa.pk])
        self.assertEqual(self.client.post(url, {"decisao": "ativa"}).status_code, 200)
        dados = {"decisao": "ativa", f"disciplina_{a.pk}": "aprovado", f"disciplina_{b.pk}": "recusado"}
        self.assertRedirects(self.client.post(url, dados), "/cadastros/")
        self.assertEqual(self.client.post(url, dados).status_code, 404)
        self.assertEqual(list(pessoa.disciplinas_validas), self.disciplinas[:1])
        self.client.logout()
        self.assertContains(self.entrar("coordenador"), "Confira o perfil")
        self.assertRedirects(self.entrar(), "/inicio/")
        for rota in [url, "/cadastros/", "/disciplinas/"]:
            self.assertEqual(self.client.post(rota, dados).status_code, 403)
        Usuario.objects.filter(pk=pessoa.pk).update(status="desativada")
        self.assertEqual(self.client.get("/inicio/").status_code, 302)

    def test_recusa(self):
        pessoa = self.cadastrar()
        self.client.force_login(self.coord)
        dados = {f"disciplina_{v.pk}": "recusado" for v in pessoa.vinculos.all()}
        dados["decisao"] = "recusada"
        url = reverse("analisar", args=[pessoa.pk])
        self.assertContains(self.client.post(url, dados), "Explique")
        self.assertEqual(self.client.post(url, dados | {"motivo": "Revisar dados"}).status_code, 302)
        self.client.logout()
        self.assertContains(self.entrar(), "Conta recusada")
        self.assertNotContains(self.entrar(), "Revisar dados")

    def test_csrf(self):
        cliente = Client(enforce_csrf_checks=True)
        for rota in ["/cadastro/", "/sair/", "/entrar/professor/", "/disciplinas/"]:
            self.assertEqual(cliente.post(rota, self.dados).status_code, 403)
