from django.urls import path

from . import views

app_name = "relatorios"

urlpatterns = [
    path("pessoal/", views.pessoal, name="pessoal"),
    path("geral/", views.geral, name="geral"),
]
