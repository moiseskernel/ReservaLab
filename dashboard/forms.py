from django import forms

from laboratorios.models import Laboratorio


class FiltrosUtilizacao(forms.Form):
    escala = forms.ChoiceField(label="Período rápido", required=False, choices=[
        ("semana", "Semana"), ("mes", "Mês"), ("periodo", "Período letivo atual"),
    ])
    de = forms.DateField(label="De", required=False, widget=forms.DateInput(attrs={"type": "date"}))
    ate = forms.DateField(label="Até", required=False, widget=forms.DateInput(attrs={"type": "date"}))
    laboratorio = forms.ModelChoiceField(
        label="Laboratório", required=False, queryset=Laboratorio.objects.filter(ativo=True),
        empty_label="Todos os laboratórios",
    )

    def clean(self):
        dados = super().clean()
        inicio, fim = dados.get("de"), dados.get("ate")
        if bool(inicio) != bool(fim):
            raise forms.ValidationError("Informe as duas datas para personalizar o intervalo.")
        if inicio and fim and inicio > fim:
            self.add_error("ate", "A data final precisa ser igual ou posterior à inicial.")
        return dados
