from datetime import date, time

from django import forms
from django.core.validators import MinValueValidator

from laboratorios.models import Laboratorio
from usuarios.models import Disciplina
from .models import Configuracao, DataIndisponivel, PeriodoLetivo, Reserva


class DataCalendario(forms.DateField):
    def __init__(self, **kwargs):
        super().__init__(widget=forms.DateInput(format="%Y-%m-%d", attrs={"type": "date"}),
                         validators=[MinValueValidator(date(1000, 1, 1))], **kwargs)


class FiltrosCentral(forms.Form):
    professor = forms.CharField(required=False, max_length=180)
    data = DataCalendario(required=False)
    laboratorio = forms.ModelChoiceField(
        label="Laboratório", queryset=Laboratorio.objects.all(), empty_label="Todos", required=False,
    )


class FiltrosPessoais(forms.Form):
    laboratorio = forms.ModelChoiceField(
        label="Laboratório", queryset=Laboratorio.objects.none(), empty_label="Todos", required=False,
    )
    data = DataCalendario(required=False)
    status = forms.ChoiceField(label="Situação", required=False)

    def __init__(self, pessoa, historico, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["laboratorio"].queryset = Laboratorio.objects.filter(
            reserva__solicitacao__usuario=pessoa,
        ).distinct()
        self.estados = [(estado, nome) for estado, nome in Reserva.Status.choices
                        if (estado in ("pendente", "aprovado")) != historico]
        self.fields["status"].choices = [("", "Todas"), *self.estados]


class Horarios(forms.Form):
    laboratorio = forms.ModelChoiceField(
        label="Laboratório", queryset=Laboratorio.objects.filter(ativo=True), empty_label="Escolha o laboratório",
    )
    data = DataCalendario()
    horas = forms.TypedMultipleChoiceField(
        label="Horários de início", choices=[(h, f"{h:02}:00") for h in range(7, 22)],
        coerce=lambda hora: time(int(hora)), widget=forms.CheckboxSelectMultiple,
    )


class Atividade(forms.Form):
    tipo = forms.ChoiceField(choices=[("avulsa", "Avulsa"), ("periodica", "Periódica")], widget=forms.RadioSelect, initial="avulsa")
    disciplina = forms.ModelChoiceField(queryset=Disciplina.objects.none())
    turma = forms.CharField(max_length=80)
    descricao_atividade = forms.CharField(label="Atividade", widget=forms.Textarea(attrs={"rows": 3}))
    justificativa_dois_labs = forms.CharField(
        label="Justificativa para dois laboratórios simultâneos", required=False,
        widget=forms.Textarea(attrs={"rows": 2}),
    )

    def __init__(self, pessoa, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["disciplina"].queryset = pessoa.disciplinas_validas


class Limites(forms.ModelForm):
    class Meta:
        model = Configuracao
        fields = ["max_blocos", "antecedencia_maxima_dias", "max_periodicos"]
        widgets = {campo: forms.NumberInput(attrs={"min": 1})
                   for campo in ("max_blocos", "antecedencia_maxima_dias", "max_periodicos")}

    def clean(self):
        dados = super().clean()
        for campo in self.fields:
            if dados.get(campo) == 0:
                self.add_error(campo, "Use um valor positivo.")
        return dados


class Periodo(forms.ModelForm):
    inicio = DataCalendario(label="Início")
    fim = DataCalendario()

    class Meta:
        model = PeriodoLetivo
        fields = ["nome", "inicio", "fim"]

    def clean(self):
        dados = super().clean()
        if dados.get("inicio") and dados.get("fim") and dados["fim"] < dados["inicio"]:
            self.add_error("fim", "O fim deve ser igual ou posterior ao início.")
        return dados


class Excecao(forms.ModelForm):
    data = DataCalendario()

    class Meta:
        model = DataIndisponivel
        fields = ["periodo", "data", "descricao"]
        labels = {"periodo": "Período"}

    def clean(self):
        dados = super().clean()
        periodo = dados.get("periodo")
        if periodo and dados.get("data") and not periodo.inicio <= dados["data"] <= periodo.fim:
            self.add_error("data", "A data precisa estar dentro do período escolhido.")
        return dados
