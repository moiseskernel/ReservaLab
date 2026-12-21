from django.urls import path

from config.urls import urlpatterns as rotas_projeto
from dashboard.views import preferencia_tema
from usuarios import views

urlpatterns = [
    *rotas_projeto,
    path("preferencias/tema/", preferencia_tema, name="preferencia_tema"),
    path("central/cadastros/", views.cadastros, name="central_cadastros"),
    path("central/disciplinas/", views.disciplinas, name="central_disciplinas"),
    path("central/senhas/", views.senhas, name="central_senhas"),
    path("central/professores/<int:pk>/", views.detalhe_professor, name="central_professor"),
    path("central/professores/<int:pk>/desativar/", views.desativar_professor, name="desativar_professor"),
    path("central/disciplinas/<int:pk>/desativar/", views.desativar_disciplina, name="desativar_disciplina"),
    path("central/pedidos-disciplinas/<int:pk>/", views.analisar_pedido_disciplina, name="analisar_pedido_disciplina"),
    path("central/recuperacoes/<int:pk>/autorizar/", views.autorizar_recuperacao, name="autorizar_recuperacao"),
    path("perfil/", views.perfil, name="perfil"),
    path("perfil/senha/", views.alterar_senha, name="alterar_senha"),
    path("perfil/disciplinas/", views.pedir_disciplina, name="pedir_disciplina"),
    path("recuperar-senha/", views.solicitar_recuperacao, name="solicitar_recuperacao"),
    path("redefinir-senha/", views.redefinir_senha, name="redefinir_senha"),
]
