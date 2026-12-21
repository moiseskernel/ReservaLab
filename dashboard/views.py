from django.contrib.auth.decorators import login_required
from django.db.models import Q
from django.http import HttpResponseBadRequest, JsonResponse
from django.shortcuts import render
from django.utils import timezone
from django.views.decorators.http import require_POST

from laboratorios.models import Laboratorio
from reservas.models import Reserva
from usuarios.models import Usuario


@login_required
def inicio(request):
    agora = timezone.localtime()
    pessoais = Reserva.objects.filter(solicitacao__usuario=request.user)
    futuras = pessoais.filter(
        Q(data__gt=agora.date()) | Q(data=agora.date(), hora_inicio__gt=agora.time()),
        status="aprovado",
    ).order_by("data", "hora_inicio")
    contexto = {
        "titulo": "Início", "hoje": agora.date(),
        "laboratorios": Laboratorio.objects.filter(ativo=True).count(),
        "proxima": futuras.select_related("laboratorio", "solicitacao__disciplina").first(),
    }
    if request.user.coordenador:
        professores = Usuario.objects.filter(perfil="professor")
        pendentes = Reserva.objects.filter(status="pendente")
        contexto.update(
            ativos=professores.filter(status="ativa").count(),
            cadastros=professores.filter(status="pendente").count(),
            pendentes=pendentes.count(),
            pedidos=pendentes.values("solicitacao").distinct().count(),
            diarias=Reserva.objects.filter(data=agora.date(), status__in=["aprovado", "concluido"]).count(),
        )
    else:
        contexto.update(futuras=futuras.count(), pendentes=pessoais.filter(status="pendente").count())
    return render(request, "inicio.html", contexto)


@login_required
@require_POST
def preferencia_tema(request):
    valor = request.POST.get("tema")
    if valor not in {"claro", "escuro"}:
        return HttpResponseBadRequest("Tema inválido.")
    if request.user.tema != valor:
        request.user.tema = valor
        request.user.save(update_fields=["tema"])
    return JsonResponse({"tema": valor})
