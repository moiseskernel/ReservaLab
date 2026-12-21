from django import forms

from laboratorios.models import Laboratorio
from usuarios.models import Disciplina, Usuario


class FiltrosRelatorio(forms.Form):
    de = forms.DateField(
        label="De", required=False, input_formats=["%Y-%m-%d"],
        widget=forms.DateInput(attrs={"type": "date"}),
    )
    ate = forms.DateField(
        label="Até", required=False, input_formats=["%Y-%m-%d"],
        widget=forms.DateInput(attrs={"type": "date"}),
    )
    situacao = forms.ChoiceField(
        label="Situação", required=False,
        choices=[("", "Todas"), ("pendente", "Pendente"), ("aprovado", "Aprovada"),
                 ("recusado", "Recusada"), ("cancelado", "Cancelada"),
                 ("expirado", "Expirada"), ("concluido", "Concluída")],
    )
    laboratorio = forms.ModelChoiceField(
        label="Laboratório", required=False, queryset=Laboratorio.objects.all(),
    )
    disciplina = forms.ModelChoiceField(
        label="Disciplina", required=False, queryset=Disciplina.objects.all(),
    )
    professor = forms.ModelChoiceField(
        label="Professor", required=False,
        queryset=Usuario.objects.filter(perfil=Usuario.Perfil.PROFESSOR).order_by("nome_completo"),
    )

    def clean(self):
        dados = super().clean()
        de, ate = dados.get("de"), dados.get("ate")
        if de and ate and de > ate:
            raise forms.ValidationError("A data inicial deve ser anterior ou igual à data final.")
        if de and ate and (ate - de).days > 366:
            raise forms.ValidationError("O intervalo máximo do relatório é de 366 dias.")
        return dados
