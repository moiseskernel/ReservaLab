from django.contrib.auth.decorators import login_required
from django.shortcuts import render

from usuarios.models import Usuario


@login_required
def inicio(request):
    contexto = {"titulo": "Início"}
    if request.user.coordenador:
        professores = Usuario.objects.filter(perfil="professor")
        contexto["ativos"] = professores.filter(status="ativa").count()
        contexto["cadastros"] = professores.filter(status="pendente").count()
    return render(request, "inicio.html", contexto)
