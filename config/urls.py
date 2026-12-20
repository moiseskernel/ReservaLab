from django.urls import path

from dashboard.views import inicio
from laboratorios import views as labs
from reservas import telas
from reservas.prazos import atualizar_antes_de_consultar
from reservas.views import agenda
from usuarios import views as contas

urlpatterns = [
    path("reservas/nova/", telas.nova, name="nova_reserva"),
    path("reservas/minhas/", telas.minhas, name="minhas_reservas"),
    path("central/reservas/", telas.central, name="central_reservas"),
    path("calendario-letivo/", telas.calendario, name="calendario_letivo"),
    path("agenda/", agenda, name="agenda"),
    path("", contas.acesso, name="acesso"),
    path("inicio/", atualizar_antes_de_consultar(inicio), name="inicio"),
    path("entrar/<str:perfil>/", contas.acesso, name="entrar"),
    path("cadastro/", contas.cadastro, name="cadastro"),
    path("sair/", contas.sair, name="sair"),
    path("cadastros/", contas.cadastros, name="cadastros"),
    path("cadastros/<int:pk>/", contas.analisar, name="analisar"),
    path("disciplinas/", contas.disciplinas, name="disciplinas"),
    path("laboratorios/", labs.listar, name="laboratorios"),
    path("laboratorios/novo/", labs.salvar, name="novo_lab"),
    path("laboratorios/<int:pk>/editar/", labs.salvar, name="editar_lab"),
    path("laboratorios/<int:pk>/desativar/", labs.desativar, name="desativar_lab"),
]
