from datetime import date, datetime, time, timedelta
from urllib.parse import urlencode

from django import forms
from django.conf import settings
from django.contrib.auth.decorators import login_required
from django.shortcuts import render
from django.utils import timezone
from django.views.decorators.http import require_safe

from laboratorios.models import Laboratorio
from .models import Ocupacao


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


def montar_grade(laboratorio, segunda, inicio, fim, agora):
    registros = Ocupacao.objects.filter(
        laboratorio=laboratorio, data__range=(segunda, segunda + timedelta(days=5)),
        hora_inicio__gte=time(inicio), hora_inicio__lt=time(fim),
    ).select_related("reserva__solicitacao__usuario", "reserva__solicitacao__disciplina", "bloqueio")
    ocupados = {(item.data, item.hora_inicio.hour): item for item in registros}
    for indice in range(6):
        dia = segunda + timedelta(days=indice)
        for hora in range(inicio, fim):
            momento = datetime.combine(dia, time(hora))
            item = ocupados.get((dia, hora))
            detalhes = {}
            estado = "disponivel"
            if item and item.bloqueio_id:
                estado = "bloqueado"
                detalhes = {"Motivo": item.bloqueio.justificativa}
            elif item:
                pedido = item.reserva.solicitacao
                estado = item.reserva.status
                detalhes = {"Professor": pedido.usuario.nome_completo,
                            "Disciplina": pedido.disciplina.nome, "Turma": pedido.turma,
                            "Atividade": pedido.descricao_atividade}
            yield {
                "start": momento.isoformat(), "end": (momento + timedelta(hours=1)).isoformat(),
                "estado": estado, "detalhes": detalhes, "passado": timezone.make_aware(momento) < agora,
                "horario": f"{dia:%d/%m/%Y} · {hora:02}:00 – {hora+1:02}:00",
            }


@login_required
@require_safe
def agenda(request):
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
                    "laboratorio": str(lab), "inicio": f"{inicio:02}:00", "fim": f"{fim:02}:00",
                    "blocos": list(montar_grade(lab, segunda, inicio, fim, agora)),
                },
            )
    return render(request, "agenda.html", contexto)
