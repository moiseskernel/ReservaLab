from datetime import time

from django import forms
from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.core.exceptions import PermissionDenied, ValidationError
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone
from django.views.decorators.http import require_http_methods, require_POST

from laboratorios.models import Laboratorio
from .forms import Atividade, DataCalendario
from .gestao import ATIVOS
from .models import Contraproposta, PeriodoLetivo, Solicitacao
from .prazos import reconciliar
from .programacoes import previa, programar, propor, responder
from .servicos import limites


class Padrao(forms.Form):
    periodo = forms.ModelChoiceField(label="Período letivo", queryset=PeriodoLetivo.objects.filter(ativo=True))
    de = DataCalendario(label="Início")
    ate = DataCalendario(label="Fim")
    dias = forms.TypedMultipleChoiceField(
        label="Repetir em", coerce=int, widget=forms.CheckboxSelectMultiple,
        choices=list(enumerate(["Segunda", "Terça", "Quarta", "Quinta", "Sexta", "Sábado"])),
    )
    laboratorios = forms.ModelMultipleChoiceField(
        label="Laboratórios", queryset=Laboratorio.objects.filter(ativo=True), widget=forms.CheckboxSelectMultiple,
    )
    horas = forms.TypedMultipleChoiceField(
        label="Horários de início", widget=forms.CheckboxSelectMultiple,
        coerce=lambda h: time(int(h)), choices=[(h, f"{h:02}:00") for h in range(7, 22)],
    )
    originais = forms.ModelMultipleChoiceField(
        label="Horários originais a substituir", queryset=None, widget=forms.CheckboxSelectMultiple,
    )

    def __init__(self, pedido, *args, **kwargs):
        super().__init__(*args, **kwargs)
        if pedido:
            self.fields["periodo"].disabled = True
            self.fields["originais"].queryset = pedido.reservas.filter(
                status__in=ATIVOS, data__gte=timezone.localdate(),
            ).order_by("data", "hora_inicio")
        else:
            del self.fields["originais"]


class DadosSemanais(Atividade):
    tipo = None


class Condicoes(forms.Form):
    motivo = forms.CharField(label="Justificativa da alteração", widget=forms.Textarea)
    prazo = forms.IntegerField(label="Prazo para resposta em horas", min_value=1, max_value=24, initial=24)


@login_required
@require_http_methods(["GET", "POST"])
def semanal(request, pk=None):
    if pk and not request.user.coordenador:
        raise PermissionDenied
    reconciliar()
    pedido = get_object_or_404(Solicitacao, pk=pk, programacao__isnull=False) if pk else None
    propria = pedido and pedido.usuario_id == request.user.pk
    dados = request.POST if request.method == "POST" else None
    hoje = timezone.localdate()
    inicial = {"de": hoje, "periodo": PeriodoLetivo.objects.filter(ativo=True, inicio__lte=hoje, fim__gte=hoje).first()}
    if pedido:
        inicial.update(periodo=pedido.programacao.periodo, ate=pedido.programacao.fim,
                       de=max(hoje, pedido.programacao.inicio))
    padrao = Padrao(pedido, dados, initial=inicial)
    confirmar = request.POST.get("etapa") == "confirmar"
    campos = dados if confirmar else None
    valores = {campo: request.POST[campo] for campo in ("motivo", "prazo", "disciplina", "turma",
               "descricao_atividade", "justificativa_dois_labs") if campo in request.POST}
    form = Condicoes(campos, initial=valores) if pedido else DadosSemanais(request.user, campos, initial=valores)
    if propria:
        del form.fields["prazo"]
    contexto = {"titulo": ("Alterar programação" if propria else "Contraproposta") if pedido else "Reserva periódica",
                "padrao": padrao, "form": form, "valores": valores, "pedido": pedido, "propria": propria, "limite": limites().max_periodicos}
    if dados is not None and padrao.is_valid() and request.POST.get("etapa") != "voltar":
        opcoes = padrao.cleaned_data.copy()
        originais = [b.pk for b in opcoes.pop("originais", [])]
        try:
            livres, conflitos = previa(**opcoes, ignorar=originais)
            marcados = set(request.POST.getlist("itens")) if confirmar else set(livres)
            contexto.update(revisao=True, livres=livres, conflitos=conflitos, marcados=marcados)
            if confirmar and form.is_valid():
                if not marcados or not marcados.issubset(livres):
                    raise ValidationError("Há horários indisponíveis ou nenhuma seleção. Revise a lista.")
                itens = [livres[chave][1] for chave in sorted(marcados)]
                if pedido:
                    propor(request.user, pedido, originais, itens, form.cleaned_data["motivo"],
                           form.cleaned_data.get("prazo", 24))
                    messages.success(request, "Programação atualizada." if propria else "Contraproposta enviada.")
                    return redirect("minhas_reservas" if propria else "central_reservas")
                programar(request.user, opcoes["periodo"], opcoes["de"], opcoes["ate"], itens, **form.cleaned_data)
                messages.success(request, "Programação aprovada." if request.user.coordenador else "Programação em análise.")
                return redirect("minhas_reservas")
        except ValidationError as erro:
            contexto["erro"] = " ".join(erro.messages)
    return render(request, "reservas/semanal.html", contexto)


@login_required
@require_POST
def resposta(request, pk):
    proposta = get_object_or_404(Contraproposta, pk=pk, solicitacao__usuario=request.user)
    try:
        responder(request.user, proposta, request.POST.get("resposta"), request.POST.get("justificativa", ""))
    except ValidationError as erro:
        messages.error(request, " ".join(erro.messages) + " Se necessário, solicite nova análise à coordenação.")
    else:
        messages.success(request, "Resposta registrada.")
    return redirect("minhas_reservas")
