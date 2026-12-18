from datetime import time

from django import forms
from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.db import IntegrityError, transaction
from django.db.models import Q
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone
from django.views.decorators.http import require_POST

from usuarios.views import coordenacao
from .models import Laboratorio


class DadosLaboratorio(forms.ModelForm):
    class Meta:
        model = Laboratorio
        fields = ["nome", "codigo", "localizacao", "capacidade", "quantidade_computadores",
                  "descricao", "recursos"]


@login_required
def listar(request):
    return render(request, "laboratorios.html", {
        "titulo": "Laboratórios", "laboratorios": Laboratorio.objects.filter(ativo=True),
    })


@coordenacao
@transaction.atomic
def salvar(request, pk=None):
    lab = get_object_or_404(Laboratorio.objects.select_for_update(), pk=pk, ativo=True) if pk else None
    form = DadosLaboratorio(request.POST if request.method == "POST" else None, instance=lab)
    if form.is_valid():
        try:
            with transaction.atomic():
                form.save()
        except IntegrityError:
            form.add_error("codigo", "Confira se o código está disponível.")
        else:
            messages.success(request, "Laboratório salvo.")
            return redirect("laboratorios")
    return render(request, "formulario.html", {
        "form": form, "titulo": "Editar laboratório" if pk else "Novo laboratório",
        "acao": "Salvar laboratório", "voltar": "laboratorios",
    })


@coordenacao
@require_POST
@transaction.atomic
def desativar(request, pk):
    lab = get_object_or_404(Laboratorio.objects.select_for_update(), pk=pk, ativo=True)
    agora = timezone.localtime()
    # Até o fluxo de cancelamento com avisos, nunca abandone uma ocupação em curso ou futura.
    afetadas = lab.ocupacao_set.filter(
        Q(data__gt=agora.date()) | Q(data=agora.date(), hora_inicio__gte=time(agora.hour))
    )
    if afetadas.exists():
        messages.error(request, "Há horários em andamento ou futuros. Laboratório mantido ativo.")
    else:
        lab.ativo = False
        lab.save(update_fields=["ativo"])
        messages.success(request, "Laboratório desativado. Histórico preservado.")
    return redirect("laboratorios")
