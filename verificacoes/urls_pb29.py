from django.urls import include, path

from .urls_pb24 import urlpatterns as rotas_existentes

urlpatterns = [*rotas_existentes, path("relatorios/", include("relatorios.urls"))]
