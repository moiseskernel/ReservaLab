from django.urls import path

from dashboard.views import inicio
from usuarios import views as contas

urlpatterns = [
    path('inicio/', inicio, name='inicio'),
    path("", contas.acesso, name="acesso"),
    path("entrar/<str:perfil>/", contas.acesso, name="entrar"),
    path("cadastro/", contas.cadastro, name="cadastro"),
    path("sair/", contas.sair, name="sair"),
    path("cadastros/", contas.cadastros, name="cadastros"),
    path("cadastros/<int:pk>/", contas.analisar, name="analisar"),
    path("disciplinas/", contas.disciplinas, name="disciplinas"),
]
