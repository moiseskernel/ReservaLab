from django.urls import include, path

from dashboard.views import inicio
from laboratorios import impacto, views as labs
from reservas import acoes, semanais, telas
from reservas.prazos import atualizar_antes_de_consultar
from reservas.views import agenda
from usuarios import views as contas

urlpatterns = [
    path("notificacoes/", include("notificacoes.urls")),
    path("reservas/periodica/", semanais.semanal, name="semanal"),
    path("reservas/<int:pk>/propor/", semanais.semanal, name="propor"),
    path("contrapropostas/<int:pk>/responder/", semanais.resposta, name="responder"),
    path("reservas/<int:pk>/editar/", acoes.alterar, {"acao": "editar"}, name="editar_reserva"),
    path("reservas/<int:pk>/cancelar/", acoes.alterar, {"acao": "cancelar"}, name="cancelar_reserva"),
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
    path("laboratorios/<int:pk>/bloqueios/", impacto.gerenciar, name="bloqueios"),
    path("laboratorios/<int:pk>/liberar/<int:codigo>/", impacto.liberar, name="liberar"),
    path("laboratorios/<int:pk>/desativar/", impacto.gerenciar, {"desativar": True}, name="desativar_lab"),
]
