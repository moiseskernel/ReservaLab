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
]
