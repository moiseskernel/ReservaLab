from django import forms
from django.conf import settings
from django.contrib.auth.forms import UserCreationForm

from .models import Disciplina, Usuario, Vinculo


class Cadastro(UserCreationForm):
    disciplinas = forms.ModelMultipleChoiceField(
        queryset=Disciplina.objects.filter(ativo=True), widget=forms.CheckboxSelectMultiple,
        label="Disciplinas solicitadas",
    )

    class Meta(UserCreationForm.Meta):
        model = Usuario
        fields = ["nome_completo", "username", "email"]
        labels = {"username": "Usuário"}
        help_texts = {"username": ""}

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["email"].help_text = f"Use o domínio @{settings.DOMINIO_EMAIL}."
        self.fields["password1"].help_text = "Use pelo menos 8 caracteres. Evite dados pessoais e senhas comuns."
        self.fields["password2"].help_text = ""

    def clean_email(self):
        email = self.cleaned_data["email"].lower()
        if email.rpartition("@")[2] != settings.DOMINIO_EMAIL:
            raise forms.ValidationError("Use o domínio institucional indicado.")
        return email


class Entrada(forms.Form):
    usuario = forms.CharField(label="Usuário", max_length=150,
                              widget=forms.TextInput(attrs={"autocomplete": "username"}))
    senha = forms.CharField(strip=False, widget=forms.PasswordInput(attrs={"autocomplete": "current-password"}))


class Analise(forms.Form):
    decisao = forms.ChoiceField(label="Conta", choices=[
        ("", "Escolha a decisão"), ("ativa", "Aprovar cadastro"), ("recusada", "Recusar cadastro"),
    ])
    motivo = forms.CharField(label="Motivo da recusa", required=False, widget=forms.Textarea(attrs={"rows": 2}))

    def __init__(self, vinculos, *args, **kwargs):
        super().__init__(*args, **kwargs)
        for vinculo in vinculos:
            self.fields[f"disciplina_{vinculo.pk}"] = forms.ChoiceField(
                label=str(vinculo.disciplina), choices=[("", "Analisar disciplina"),
                                                       ("aprovado", "Aprovar"), ("recusado", "Recusar")],
            )
        self.order_fields(["decisao", *[f"disciplina_{v.pk}" for v in vinculos], "motivo"])

    def clean(self):
        dados = super().clean()
        if dados.get("decisao") == "recusada" and not dados.get("motivo"):
            self.add_error("motivo", "Explique a recusa do cadastro.")
        return dados


class NovaDisciplina(forms.ModelForm):
    class Meta:
        model = Disciplina
        fields = ["nome", "codigo"]
