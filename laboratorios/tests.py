from django.core.management import call_command
from django.test import TestCase, override_settings

from usuarios.models import Usuario
from .models import Laboratorio


@override_settings(DEMONSTRACAO=True)
class Laboratorios(TestCase):
    def setUp(self):
        call_command("demonstracao")
        self.dados = dict(nome="Exemplo", codigo="LAB 04", localizacao="Sala X", descricao="Teste",
                          recursos="Quadro", capacidade=20, quantidade_computadores=18, ativo=False)
        self.client.force_login(Usuario.objects.get(username="coord.demo"))

    def test_permissoes(self):
        self.client.force_login(Usuario.objects.get(username="prof.demo"))
        self.assertContains(self.client.get("/laboratorios/"), "Projetor")
        for caminho in ["novo", "1/editar", "1/desativar"]:
            self.assertEqual(self.client.post(f"/laboratorios/{caminho}/", self.dados).status_code, 403)
        self.assertEqual(Laboratorio.objects.count(), 3)

    def test_ciclo_e_validacao(self):
        url = "/laboratorios/novo/"
        for dados in [{"capacidade": -1}, {"quantidade_computadores": -1}, {"codigo": "LAB 01"}]:
            self.assertEqual(self.client.post(url, self.dados | dados).status_code, 200)
        self.assertRedirects(self.client.post(url, self.dados), "/laboratorios/")
        lab = Laboratorio.objects.get(codigo="LAB 04", ativo=True)
        prefixo = f"/laboratorios/{lab.pk}/"
        self.client.post(prefixo + "editar/", self.dados | {"nome": "Alterado"})
        self.assertEqual(self.client.get(prefixo + "desativar/").status_code, 200)
        previa = self.client.get(prefixo + "desativar/").context["previa"]
        self.assertRedirects(self.client.post(prefixo + "desativar/", {"previa": previa}), "/laboratorios/")
        lab.refresh_from_db()
        self.assertFalse(lab.ativo)
        self.assertEqual(lab.nome, "Alterado")
        self.assertNotContains(self.client.get("/laboratorios/"), "Alterado")

    def test_protege_ocupacoes(self):
        lab = Laboratorio.objects.first()
        resposta = self.client.post(f"/laboratorios/{lab.pk}/desativar/", follow=True)
        self.assertContains(resposta, "mantido ativo")
        self.assertEqual(lab.ocupacao_set.count(), 12)
