from django.http import HttpResponse
from django.urls import include, path

from config.urls import urlpatterns as rotas_projeto
from dashboard.views import preferencia_tema
from usuarios import views as contas


def destino_teste(request):
    return HttpResponse(status=204)


urlpatterns = [
    *rotas_projeto,
    path("central/reservas/", destino_teste, name="central_reservas"),
    path("reservas/minhas/", destino_teste, name="minhas_reservas"),
    path("preferencias/tema/", preferencia_tema, name="preferencia_tema"),
    path("central/cadastros/", contas.cadastros, name="central_cadastros"),
    path("central/disciplinas/", contas.disciplinas, name="central_disciplinas"),
    path("central/senhas/", contas.senhas, name="central_senhas"),
    path("central/professores/<int:pk>/", contas.detalhe_professor, name="central_professor"),
    path("central/professores/<int:pk>/desativar/", contas.desativar_professor, name="desativar_professor"),
    path("central/disciplinas/<int:pk>/desativar/", contas.desativar_disciplina, name="desativar_disciplina"),
    path("central/pedidos-disciplinas/<int:pk>/", contas.analisar_pedido_disciplina, name="analisar_pedido_disciplina"),
    path("central/recuperacoes/<int:pk>/autorizar/", contas.autorizar_recuperacao, name="autorizar_recuperacao"),
    path("perfil/", contas.perfil, name="perfil"),
    path("perfil/senha/", contas.alterar_senha, name="alterar_senha"),
    path("perfil/disciplinas/", contas.pedir_disciplina, name="pedir_disciplina"),
    path("recuperar-senha/", contas.solicitar_recuperacao, name="solicitar_recuperacao"),
    path("redefinir-senha/", contas.redefinir_senha, name="redefinir_senha"),
    path("notificacoes/", include("notificacoes.urls")),
]
