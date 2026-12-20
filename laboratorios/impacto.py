from datetime import datetime, time, timedelta

from django import forms
from django.contrib import messages
from django.core import signing
from django.core.exceptions import ValidationError
from django.db import transaction
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone
from django.views.decorators.http import require_http_methods, require_POST

from reservas.forms import DataCalendario
from reservas.gestao import ATIVOS, encerrar
from reservas.models import Bloqueio, Ocupacao, Reserva
from reservas.prazos import dentro_do_prazo, inicio, reconciliar
from usuarios.models import Usuario
from usuarios.views import coordenacao
from .models import Laboratorio


class Intervalo(forms.Form):
    data = DataCalendario()
    inicio = forms.TypedChoiceField(label="Início", coerce=int, choices=[(h, f"{h:02}:00") for h in range(7, 22)])
    fim = forms.TypedChoiceField(label="Fim", coerce=int, choices=[(h, f"{h:02}:00") for h in range(8, 23)])
    motivo = forms.CharField(label="Justificativa", widget=forms.Textarea)

    def clean(self):
        dados = super().clean()
        dia = dados.get("data")
        if dia and (dia.weekday() == 6 or dia < timezone.localdate()):
            self.add_error("data", "Escolha uma data de segunda a sábado, a partir de hoje.")
        if dados.get("fim") and dados.get("inicio") and dados["fim"] <= dados["inicio"]:
            self.add_error("fim", "Informe um horário após o início.")
        return dados


def avaliar(lab, dados, agora):
    consulta = Reserva.objects.filter(laboratorio=lab, status__in=ATIVOS, data__gte=agora.date())
    vagas, impedidos, afetados = [], [], []
    if dados:
        dia = dados["data"]
        ocupados = {o.hora_inicio: o for o in Ocupacao.objects.filter(
            laboratorio=lab, data=dia).select_related("reserva__solicitacao")}
        for h in range(dados["inicio"], dados["fim"]):
            instante = timezone.make_aware(datetime.combine(dia, time(h)))
            item = ocupados.get(time(h))
            if instante + timedelta(hours=1) <= agora or (item and item.bloqueio_id):
                impedidos.append(f"{h:02}h · encerrado ou já bloqueado")
            elif item and not dentro_do_prazo(item.reserva, agora):
                impedidos.append(f"{h:02}h · reserva fora do prazo de cancelamento")
            else:
                vagas.append(instante)
                if item:
                    afetados.append(item.reserva)
    else:
        for bloco in consulta.select_related("solicitacao").order_by("data", "hora_inicio", "pk"):
            if inicio(bloco) >= agora:
                afetados.append(bloco)
            elif inicio(bloco) + timedelta(hours=1) > agora:
                impedidos.append(f"{bloco} em andamento. Aguarde o término antes de desativar.")
    return vagas, impedidos, afetados


def resumo(lab, dados, vagas, afetados):
    return [lab.pk, dados.get("motivo", ""), [v.isoformat() for v in vagas],
            sorted([[b.pk, b.status] for b in afetados])]


@transaction.atomic
def aplicar(lab, dados, previa):
    # Primeiro os professores, depois o laboratório. A prévia é conferida sob trava.
    autores = Reserva.objects.filter(pk__in=[i for i, _ in previa[3]]).values("solicitacao__usuario_id")
    list(Usuario.objects.select_for_update().filter(pk__in=autores).order_by("pk"))
    lab = get_object_or_404(Laboratorio.objects.select_for_update(), pk=lab.pk, ativo=True)
    agora = timezone.localtime()
    vagas, impedidos, afetados = avaliar(lab, dados, agora)
    if resumo(lab, dados, vagas, afetados) != previa or (not dados and impedidos) or (dados and not vagas):
        raise ValidationError("O impacto mudou. Revise a lista antes de confirmar.")
    blocos = list(Reserva.objects.select_for_update().filter(pk__in=[b.pk for b in afetados]).order_by("pk"))
    encerrar(blocos, agora, dados.get("motivo", "Desativação do laboratório"), "bloqueio" if dados else "desativacao")
    if not dados:
        lab.ativo = False
        lab.desativado_em = agora
        lab.save(update_fields=["ativo", "desativado_em"])
        return "Laboratório desativado. Histórico preservado."
    # Cada hora pode ser liberada separadamente, inclusive após um bloqueio parcial.
    for instante in vagas:
        bloqueio = Bloqueio.objects.create(laboratorio=lab, inicio=instante, fim=instante + timedelta(hours=1),
                                           justificativa=dados["motivo"])
        Ocupacao.objects.create(laboratorio=lab, data=instante.date(), hora_inicio=instante.time(), bloqueio=bloqueio)
    return f"{len(vagas)} horário(s) bloqueado(s)."


@coordenacao
@require_http_methods(["GET", "POST"])
def gerenciar(request, pk, desativar=False):
    reconciliar()
    lab = get_object_or_404(Laboratorio, pk=pk, ativo=True)
    form = None if desativar else Intervalo(request.POST or None, initial={"data": timezone.localdate()})
    contexto = {"lab": lab, "form": form, "titulo": "Desativar laboratório" if desativar else "Bloquear horários"}
    if desativar or form.is_valid():
        dados = {} if desativar else form.cleaned_data
        vagas, impedidos, afetados = avaliar(lab, dados, timezone.localtime())
        chave = request.POST.get("previa")
        if request.method == "POST" and chave:
            try:
                anterior = signing.loads(chave, salt="impacto")
                resultado = aplicar(lab, dados, anterior)
                messages.success(request, resultado)
                return redirect("laboratorios" if desativar else "bloqueios", **({} if desativar else {"pk": pk}))
            except (signing.BadSignature, ValidationError):
                messages.error(request, "Impacto alterado. Verifique a lista e confirme novamente.")
        contexto.update(
            previa=signing.dumps(resumo(lab, dados, vagas, afetados), salt="impacto", compress=True),
            vagas=vagas, afetados=afetados, impedidos=impedidos,
            permitido=not impedidos if desativar else bool(vagas),
        )
    contexto["ativos"] = Bloqueio.objects.filter(
        laboratorio=lab, ativo=True, fim__gt=timezone.now()).order_by("inicio")
    return render(request, "laboratorios/impacto.html", contexto)


@coordenacao
@require_POST
@transaction.atomic
def liberar(request, pk, codigo):
    lab = get_object_or_404(Laboratorio.objects.select_for_update(), pk=pk, ativo=True)
    bloqueio = get_object_or_404(Bloqueio.objects.select_for_update(), pk=codigo, laboratorio=lab, ativo=True)
    motivo = request.POST.get("motivo", "").strip()
    if motivo and bloqueio.fim > timezone.now():
        bloqueio.ativo = False
        bloqueio.motivo_desbloqueio = motivo
        bloqueio.liberado_em = timezone.now()
        bloqueio.save()
        Ocupacao.objects.filter(bloqueio=bloqueio).delete()
        messages.success(request, "Horário desbloqueado.")
    else:
        messages.error(request, "Informe o motivo antes do término do bloqueio.")
    return redirect("bloqueios", pk=pk)
