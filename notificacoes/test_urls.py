from django.http import HttpResponse
from django.urls import include, path

from config.urls import urlpatterns as rotas_projeto
from dashboard.views import preferencia_tema


def destino_teste(request):
    return HttpResponse(status=204)


urlpatterns = [
    *rotas_projeto,
    path("central/reservas/", destino_teste, name="central_reservas"),
    path("reservas/minhas/", destino_teste, name="minhas_reservas"),
    path("preferencias/tema/", preferencia_tema, name="preferencia_tema"),
    path("notificacoes/", include("notificacoes.urls")),
]
