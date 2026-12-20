from datetime import date, timedelta

from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.core.exceptions import ValidationError
from django.core.paginator import Paginator
from django.db import transaction
from django.forms import formset_factory
from django.http import HttpResponseBadRequest, JsonResponse
from django.shortcuts import redirect, render
from django.utils import timezone
from django.views.decorators.http import require_http_methods, require_safe

from usuarios.views import coordenacao
from .forms import Atividade, Excecao, FiltrosCentral, FiltrosPessoais, Horarios, Limites, Periodo
from .models import Contraproposta, PeriodoLetivo, Reserva, Solicitacao
from .prazos import dentro_do_prazo, inicio, reconciliar
from .servicos import decidir, limites, solicitar, validar_horarios


@login_required
@require_http_methods(["GET", "POST"])
def nova(request):
    if request.POST.get("tipo") == "periodica":
        return redirect("semanal")
    configuracao = limites()
    hoje = timezone.localdate()
    enviado = request.method == "POST"
    dados = request.POST if enviado else None
    inicial = {"laboratorio": request.GET.get("laboratorio"), "data": hoje}
    try:
        dia = date.fromisoformat(request.GET.get("data", ""))
        if dia >= hoje:
            inicial["data"] = dia
    except ValueError:
        pass
    hora = request.GET.get("hora", "")
    if hora in [str(h) for h in range(7, 22)]:
        inicial["horas"] = [hora]
    grade = formset_factory(Horarios, extra=0, min_num=1, validate_min=True,
                            max_num=configuracao.max_blocos, validate_max=True)
    horarios = grade(dados, prefix="grade", initial=None if enviado else [inicial])
    atividade = Atividade(request.user, dados)
    previa = enviado and request.POST.get("acao") == "conferir"
    selecao_valida = enviado and horarios.is_valid()
    if selecao_valida:
        itens = [(linha["laboratorio"].pk, linha["data"], hora)
                 for linha in horarios.cleaned_data if linha for hora in linha["horas"]]
        if previa:
            try:
                exige = validar_horarios(request.user, itens, timezone.localtime())
            except ValidationError as erro:
                return JsonResponse({"erro": " ".join(erro.messages)})
            return JsonResponse({"justificar": exige})
    elif previa:
        return JsonResponse({"erro": "Revise os laboratórios, as datas e os horários."})
    if selecao_valida and atividade.is_valid():
        campos = atividade.cleaned_data.copy()
        campos.pop("tipo")
        try:
            pedido = solicitar(request.user, itens, **campos)
        except ValidationError as erro:
            atividade.add_error(None, erro)
        else:
            resultado = "aprovada" if request.user.coordenador else "enviada para análise"
            messages.success(request, f"Solicitação #{pedido.pk} {resultado}.")
            return redirect("minhas_reservas")
    return render(request, "reservas/nova.html", {
        "titulo": "Nova reserva", "horarios": horarios, "atividade": atividade,
        "configuracao": configuracao, "hoje": hoje,
        "ultima_data": hoje + timedelta(days=configuracao.antecedencia_maxima_dias),
        "possui_disciplina": request.user.disciplinas_validas.exists(),
    })


@login_required
@require_safe
def minhas(request):
    reconciliar()
    historico = request.GET.get("aba") == "historico"
    filtros = FiltrosPessoais(request.user, historico, request.GET)
    consulta = Reserva.objects.filter(solicitacao__usuario=request.user)
    if filtros.is_valid():
        consulta = consulta.filter(status__in=[estado for estado, _ in filtros.estados])
        consulta = consulta.filter(**{chave: valor for chave, valor in filtros.cleaned_data.items() if valor})
    else:
        consulta = consulta.none()
    pedidos = Solicitacao.objects.filter(
        usuario=request.user, pk__in=consulta.values("solicitacao_id"),
    ).prefetch_related("reservas").order_by("-pk")
    pagina = Paginator(pedidos, 20).get_page(request.GET.get("pagina"))
    visiveis = set(consulta.filter(solicitacao__in=list(pagina)).values_list("pk", flat=True))
    grupos = []
    agora = timezone.localtime()
    for pedido in pagina:
        blocos = sorted((bloco for bloco in pedido.reservas.all() if bloco.pk in visiveis),
                        key=lambda bloco: (bloco.data, bloco.hora_inicio, bloco.laboratorio_id))
        for bloco in blocos:
            bloco.editavel = not historico and inicio(bloco) >= agora
            bloco.cancelavel = not historico and dentro_do_prazo(bloco, agora)
        if blocos:
            grupos.append((pedido, blocos))
    return render(request, "reservas/minhas.html", {
        "propostas": Contraproposta.objects.filter(solicitacao__usuario=request.user, status="aguardando")
            .select_related("solicitacao").prefetch_related("itens", "substituidos") if not historico else [],
        "titulo": "Minhas reservas", "grupos": grupos, "historico": historico,
        "filtros": filtros, "pagina": pagina,
    })


def ler_decisoes(dados):
    decisoes = {}
    comum = dados.get("motivo_comum", "").strip()
    for campo, valor in dados.items():
        if campo.startswith("decisao_") and valor:
            codigo = campo.removeprefix("decisao_")
            if not codigo.isascii() or not codigo.isdecimal() or len(codigo) > 18:
                raise ValidationError("Bloco inválido.")
            motivo = dados.get(f"motivo_{codigo}", "").strip() or comum
            decisoes[int(codigo)] = (valor, motivo)
    return decisoes


@coordenacao
@require_http_methods(["GET", "POST"])
def central(request):
    erro = ""
    if request.method == "POST":
        try:
            decidir(request.user, ler_decisoes(request.POST))
        except ValidationError as falha:
            erro = " ".join(falha.messages)
        else:
            messages.success(request, "Decisões registradas.")
            return redirect(request.get_full_path())
    reconciliar()
    filtros = FiltrosCentral(request.GET)
    blocos = Reserva.objects.filter(status="pendente").select_related("solicitacao").order_by(
        "solicitacao_id", "data", "hora_inicio", "laboratorio_id",
    )
    if filtros.is_valid():
        dados = filtros.cleaned_data
        if dados["professor"]:
            blocos = blocos.filter(solicitacao__nome_professor__icontains=dados["professor"])
        for campo in ("laboratorio", "data"):
            if dados[campo]:
                blocos = blocos.filter(**{campo: dados[campo]})
    else:
        blocos = blocos.none()
    pagina = Paginator(blocos, 100).get_page(request.GET.get("pagina"))
    blocos = list(pagina)
    for bloco in blocos:
        bloco.escolha = request.POST.get(f"decisao_{bloco.pk}", "")
        bloco.motivo = request.POST.get(f"motivo_{bloco.pk}", "")
    return render(request, "central/reservas.html", {
        "titulo": "Solicitações", "aba_ativa": "reservas", "blocos": blocos, "erro": erro,
        "filtros": filtros, "pagina": pagina,
    })


@coordenacao
@require_http_methods(["GET", "POST"])
@transaction.atomic
def calendario(request):
    acao = request.POST.get("acao") if request.method == "POST" else None
    configuracao = limites()
    formularios = {
        "limites": Limites(request.POST if acao == "limites" else None, instance=configuracao),
        "periodo": Periodo(request.POST if acao == "periodo" else None),
        "excecao": Excecao(request.POST if acao == "excecao" else None),
    }
    if request.method == "POST":
        if acao not in formularios:
            return HttpResponseBadRequest()
        formulario = formularios[acao]
        if formulario.is_valid():
            formulario.save()
            messages.success(request, "Calendário e limites atualizados.")
            return redirect("calendario_letivo")
    return render(request, "reservas/calendario.html", {
        "titulo": "Períodos e limites", "formularios": formularios,
        "periodos": PeriodoLetivo.objects.prefetch_related("excecoes"),
    })
