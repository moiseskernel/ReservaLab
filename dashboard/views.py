from calendar import monthrange
from datetime import timedelta

from django.contrib.auth.decorators import login_required
from django.db.models import Count, Q
from django.http import HttpResponseBadRequest, JsonResponse
from django.shortcuts import render
from django.utils import timezone
from django.views.decorators.http import require_POST

from laboratorios.models import Laboratorio
from reservas.consultas import (
    disponibilidade_agora, periodo_atual, propostas_pendentes, consultar, urgentes, utilizacao,
)
from reservas.models import Reserva, Solicitacao
from usuarios.models import Usuario

from .forms import FiltrosUtilizacao


def intervalo_grafico(dados, hoje):
    escala = dados.get("escala") or "semana"
    if dados.get("de") and dados.get("ate"):
        return dados["de"], dados["ate"]
    if escala == "periodo":
        periodo = periodo_atual(hoje)
        if periodo:
            return periodo.inicio, periodo.fim
        return hoje, hoje
    if escala == "mes":
        ultimo_dia = monthrange(hoje.year, hoje.month)[1]
        return hoje.replace(day=1), hoje.replace(day=ultimo_dia)
    inicio_semana = hoje - timedelta(days=hoje.weekday())
    return inicio_semana, inicio_semana + timedelta(days=6)


@login_required
def inicio(request):
    agora = timezone.localtime()
    hoje = agora.date()
    pessoais = Reserva.objects.filter(solicitacao__usuario=request.user)
    futuras = pessoais.filter(
        Q(data__gt=hoje) | Q(data=hoje, hora_inicio__gt=agora.time()), status=Reserva.Status.APROVADO,
    ).order_by("data", "hora_inicio", "pk")
    contexto = {
        "titulo": "Início", "hoje": hoje,
        "laboratorios": Laboratorio.objects.filter(ativo=True).count(),
        "proxima": futuras.select_related("laboratorio", "solicitacao__disciplina").first(),
    }
    if not request.user.coordenador:
        periodo = periodo_atual(hoje)
        concluidas = pessoais.filter(status=Reserva.Status.CONCLUIDO)
        if periodo:
            concluidas = concluidas.filter(data__range=(periodo.inicio, periodo.fim))
        else:
            concluidas = concluidas.none()
        contexto.update(
            futuras=futuras.count(),
            pendentes=pessoais.filter(status=Reserva.Status.PENDENTE).count(),
            concluidas=concluidas.count(),
            propostas=propostas_pendentes(request.user),
        )
        return render(request, "inicio.html", contexto)

    blocos_pendentes = Reserva.objects.filter(status=Reserva.Status.PENDENTE)
    professores = Usuario.objects.filter(perfil=Usuario.Perfil.PROFESSOR)
    hoje_autorizadas = consultar(request.user, geral=True, de=hoje, ate=hoje).filter(
        status__in=[Reserva.Status.APROVADO, Reserva.Status.CONCLUIDO],
    )
    estados_laboratorios = disponibilidade_agora(request.user)
    recentes = Solicitacao.objects.filter(reservas__status=Reserva.Status.PENDENTE).annotate(
        blocos_pendentes=Count("reservas", filter=Q(reservas__status=Reserva.Status.PENDENTE)),
    ).select_related("usuario", "disciplina").order_by("-data_solicitacao", "-pk")[:5]

    filtros = FiltrosUtilizacao(request.GET if request.GET else {"escala": "semana"})
    if filtros.is_valid():
        de, ate = intervalo_grafico(filtros.cleaned_data, hoje)
        laboratorio = filtros.cleaned_data.get("laboratorio")
    else:
        dados = {"escala": "semana"}
        de, ate = intervalo_grafico(dados, hoje)
        laboratorio = None
    dados_utilizacao = utilizacao(request.user, de, ate, laboratorio)
    contexto.update(
        ativos=professores.filter(status=Usuario.Status.ATIVA).count(),
        cadastros=professores.filter(status=Usuario.Status.PENDENTE).count(),
        pendentes=blocos_pendentes.count(),
        pedidos=blocos_pendentes.values("solicitacao_id").distinct().count(),
        diarias=hoje_autorizadas.count(),
        livres=list(estados_laboratorios.values()).count("livre"),
        ocupados=list(estados_laboratorios.values()).count("ocupado"),
        em_analise=list(estados_laboratorios.values()).count("pendente"),
        bloqueados=list(estados_laboratorios.values()).count("bloqueado"),
        fechados=list(estados_laboratorios.values()).count("fechado"),
        recentes=recentes,
        urgentes=urgentes(request.user),
        novos_cadastros=professores.filter(status=Usuario.Status.PENDENTE).order_by("date_joined")[:5],
        filtros_utilizacao=filtros,
        utilizacao=dados_utilizacao,
        intervalo_utilizacao=(de, ate),
        laboratorio_utilizacao=laboratorio,
    )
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
