from datetime import time

from django import forms
from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.core import signing
from django.core.exceptions import ValidationError
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone
from django.views.decorators.http import require_http_methods

from laboratorios.models import Laboratorio
from .forms import Atividade, DataCalendario
from .gestao import ATIVOS, alcance, cancelar, conferir_dono, editar
from .models import Reserva
from .prazos import dentro_do_prazo, inicio, reconciliar


class Edicao(Atividade):
    tipo = None
    laboratorio = forms.ModelChoiceField(label="Laboratório", queryset=Laboratorio.objects.filter(ativo=True))
    data = DataCalendario()
    hora = forms.TypedChoiceField(label="Início", choices=[(h, f"{h:02}:00") for h in range(7, 22)],
                                  coerce=lambda h: time(int(h)))
    field_order = ["laboratorio", "data", "hora"]


class Cancelamento(forms.Form):
    motivo = forms.CharField(required=False, label="Motivo (opcional)")


@login_required
@require_http_methods(["GET", "POST"])
def alterar(request, pk, acao):
    reconciliar()
    consulta = Reserva.objects.select_related("solicitacao")
    if not request.user.coordenador:
        consulta = consulta.filter(solicitacao__usuario=request.user)
    bloco = get_object_or_404(consulta, pk=pk)
    pedido = bloco.solicitacao
    conferir_dono(request.user, pedido)
    voltar = "minhas_reservas" if request.user.pk == pedido.usuario_id else "agenda"
    agora = timezone.localtime()
    edicao = acao == "editar"
    dados = request.POST if request.method == "POST" else None
    escopo = request.GET.get("escopo", "bloco")
    if bloco.status not in ATIVOS or (edicao and inicio(bloco) < agora):
        messages.error(request, "Este horário não permite mais a alteração.")
        return redirect(voltar)
    if edicao:
        titulo = "Editar reserva"
        form = Edicao(pedido.usuario, dados, initial={
            "laboratorio": bloco.laboratorio_id, "data": bloco.data, "hora": bloco.hora_inicio.hour,
            "disciplina": pedido.disciplina_id, "turma": pedido.turma, "descricao_atividade": pedido.descricao_atividade,
            "justificativa_dois_labs": pedido.justificativa_dois_labs,
        })
        afetados = [bloco]
    else:
        titulo = "Cancelar reserva"
        form = Cancelamento(dados)
        try:
            afetados = [b for b in alcance(bloco, escopo).order_by("data", "hora_inicio", "pk")
                        if dentro_do_prazo(b, agora)]
        except ValidationError:
            afetados = []
        if not afetados:
            messages.error(request, "Nenhum horário dentro do prazo de cancelamento.")
            return redirect(voltar)
    resumo = [request.user.pk, acao, escopo, pk, [[b.pk, b.status] for b in afetados]]
    if dados is not None and form.is_valid():
        try:
            if signing.loads(dados.get("previa", ""), salt="alterar") != resumo:
                raise ValidationError("Os horários mudaram. Revise o impacto antes de confirmar.")
            if edicao:
                editar(request.user, bloco, **form.cleaned_data)
                messages.success(request, "Reserva atualizada.")
            else:
                total = cancelar(request.user, bloco, escopo, form.cleaned_data["motivo"], [b.pk for b in afetados])
                messages.success(request, f"Cancelamento confirmado para {total} bloco(s).")
            return redirect(voltar)
        except signing.BadSignature:
            form.add_error(None, "Confira os dados e confirme novamente.")
        except ValidationError as erro:
            form.add_error(None, erro)
    return render(request, "reservas/alterar.html", {
        "titulo": titulo, "form": form, "pedido": pedido, "afetados": afetados, "edicao": edicao,
        "voltar": voltar, "previa": signing.dumps(resumo, salt="alterar", compress=True),
        "opcoes": [("bloco", "Este horário"), ("dia", "Este dia"), ("futuras", "Programação futura")],
        "programacao": pedido.programacao_id and not edicao, "escopo": escopo,
    })
