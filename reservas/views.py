from datetime import date, datetime, time, timedelta
from urllib.parse import urlencode

from django import forms
from django.conf import settings
from django.contrib.auth.decorators import login_required
from django.shortcuts import render
from django.urls import reverse
from django.utils import timezone
from django.views.decorators.http import require_safe

from laboratorios.models import Laboratorio
from .models import Ocupacao, Reserva
from .prazos import dentro_do_prazo, reconciliar
from .servicos import impedimento, limites


class Filtros(forms.Form):
    laboratorio = forms.ModelChoiceField(label="Laboratório", empty_label=None,
                                          queryset=Laboratorio.objects.filter(ativo=True))
    data = forms.DateField(label="Data", input_formats=["%Y-%m-%d"],
                           widget=forms.DateInput(format="%Y-%m-%d", attrs={"type": "date"}))
    turno = forms.ChoiceField(label="Turno", choices=[
        ("todos", "Dia inteiro"),
        *((chave, f"{nome} · {inicio:02}–{fim:02}h") for chave, (nome, inicio, fim) in settings.TURNOS.items()),
    ])

    def clean_data(self):
        valor = self.cleaned_data["data"]
        if not date(1000, 1, 8) <= valor <= date(9999, 12, 18):
            raise forms.ValidationError("Escolha uma data dentro do intervalo da agenda.")
        return valor


def montar_grade(laboratorio, segunda, inicio, fim, agora, pessoa=None):
    registros = Ocupacao.objects.filter(
        laboratorio=laboratorio, data__range=(segunda, segunda + timedelta(days=5)),
        hora_inicio__gte=time(inicio), hora_inicio__lt=time(fim),
    ).select_related("reserva__solicitacao", "bloqueio")
    ocupados = {(item.data, item.hora_inicio.hour): item for item in registros}
    concluidas = Reserva.objects.filter(
        laboratorio=laboratorio, data__range=(segunda, segunda + timedelta(days=5)), status="concluido",
    ).select_related("solicitacao")
    anteriores = {(r.data, r.hora_inicio.hour): r for r in concluidas}
    configuracao = limites()
    for indice in range(6):
        dia = segunda + timedelta(days=indice)
        motivo = impedimento(dia, agora.date(), configuracao)
        for hora in range(inicio, fim):
            momento = datetime.combine(dia, time(hora))
            item = ocupados.get((dia, hora))
            reserva = item.reserva if item else anteriores.get((dia, hora))
            detalhes = {}
            acoes = {}
            estado = "disponivel"
            if item and item.bloqueio_id:
                estado = "bloqueado"
                detalhes = {"Motivo": item.bloqueio.justificativa}
            elif reserva:
                pedido = reserva.solicitacao
                estado = reserva.status
                if pessoa and (pessoa.coordenador or pessoa.pk == pedido.usuario_id) and estado in ("pendente", "aprovado"):
                    terceiro = pedido.usuario_id != pessoa.pk
                    if timezone.make_aware(momento) >= agora and not (terceiro and pedido.programacao_id):
                        acoes["Editar"] = reverse("editar_reserva", args=[reserva.pk])
                    if pessoa.coordenador and pedido.programacao_id and timezone.make_aware(momento) > agora:
                        acoes["Alterar programação" if not terceiro else "Contraproposta"] = reverse("propor", args=[pedido.pk])
                    if dentro_do_prazo(reserva, agora):
                        acoes["Cancelar"] = reverse("cancelar_reserva", args=[reserva.pk])
                detalhes = {"Professor": pedido.nome_professor,
                            "Disciplina": pedido.nome_disciplina, "Turma": pedido.turma,
                            "Atividade": pedido.descricao_atividade}
            elif motivo:
                detalhes = {"Calendário": motivo}
            yield {
                "start": momento.isoformat(), "end": (momento + timedelta(hours=1)).isoformat(),
                "estado": estado, "detalhes": detalhes, "passado": timezone.make_aware(momento) < agora,
                "impedimento": motivo, "acoes": acoes,
                "horario": f"{dia:%d/%m/%Y} · {hora:02}:00 – {hora+1:02}:00",
            }


@login_required
@require_safe
def agenda(request):
    reconciliar()
    agora = timezone.localtime()
    primeiro = Laboratorio.objects.filter(ativo=True).first()
    contexto = {"titulo": "Agenda"}
    if primeiro:
        filtros = Filtros({
            "laboratorio": request.GET.get("laboratorio", primeiro.pk),
            "data": request.GET.get("data", agora.date().isoformat()),
            "turno": request.GET.get("turno", "todos"),
        })
        contexto["filtros"] = filtros
        if filtros.is_valid():
            dados = filtros.cleaned_data
            lab, dia, turno = dados["laboratorio"], dados["data"], dados["turno"]
            segunda = dia - timedelta(days=dia.weekday())
            _, inicio, fim = settings.TURNOS.get(turno, ("", 7, 22))

            def parametros(data):
                return urlencode({"laboratorio": lab.pk, "data": data.isoformat(), "turno": turno})

            contexto.update(
                segunda=segunda, sabado=segunda + timedelta(days=5),
                anterior=parametros(segunda - timedelta(days=7)),
                proxima=parametros(segunda + timedelta(days=7)), hoje=parametros(agora.date()),
                calendario={
                    "segunda": segunda.isoformat(), "hoje": agora.date().isoformat(),
                    "laboratorio": str(lab), "codigo": lab.pk,
                    "inicio": f"{inicio:02}:00", "fim": f"{fim:02}:00",
                    "blocos": list(montar_grade(lab, segunda, inicio, fim, agora, request.user)),
                },
            )
    return render(request, "agenda.html", contexto)
