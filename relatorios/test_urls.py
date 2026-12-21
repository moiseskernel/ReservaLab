from django.urls import include, path
from config.urls import urlpatterns as rotas_projeto

urlpatterns = [*rotas_projeto, path("relatorios/", include("relatorios.urls"))]
