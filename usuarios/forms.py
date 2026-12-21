from django import forms
from django.conf import settings
from django.contrib.auth import password_validation
from django.contrib.auth.forms import PasswordChangeForm, SetPasswordForm, UserCreationForm

from .models import Disciplina, PedidoDisciplina, Usuario, Vinculo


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
        self.vinculos = list(vinculos)
        super().__init__(*args, **kwargs)
        for vinculo in self.vinculos:
            self.fields[f"disciplina_{vinculo.pk}"] = forms.ChoiceField(
                label=str(vinculo.disciplina), choices=[("", "Analisar disciplina"),
                                                       ("aprovado", "Aprovar"), ("recusado", "Recusar")],
            )
        self.order_fields(["decisao", *[f"disciplina_{v.pk}" for v in self.vinculos], "motivo"])

    def clean(self):
        dados = super().clean()
        if dados.get("decisao") == "recusada" and not dados.get("motivo"):
            self.add_error("motivo", "Explique a recusa do cadastro.")
        if dados.get("decisao") == "ativa" and not any(
            dados.get(f"disciplina_{vinculo.pk}") == Vinculo.Status.APROVADO
            for vinculo in self.vinculos
        ):
            self.add_error("decisao", "Aprove ao menos uma disciplina para ativar o professor.")
        return dados


class NovaDisciplina(forms.ModelForm):
    class Meta:
        model = Disciplina
        fields = ["nome", "codigo"]


class Perfil(forms.ModelForm):
    senha_atual = forms.CharField(label="Senha atual", strip=False, required=False,
                                  widget=forms.PasswordInput(attrs={"autocomplete": "current-password"}))

    class Meta:
        model = Usuario
        fields = ["nome_completo", "email"]

    def __init__(self, pessoa, *args, **kwargs):
        self.pessoa = pessoa
        super().__init__(*args, **kwargs)

    def clean_email(self):
        email = self.cleaned_data["email"].strip().lower()
        if email == self.pessoa.email:
            return email
        if email.rpartition("@")[2] != settings.DOMINIO_EMAIL:
            raise forms.ValidationError("Use o domínio institucional indicado.")
        if Usuario.objects.exclude(pk=self.pessoa.pk).filter(email__iexact=email).exists():
            raise forms.ValidationError("Este e-mail já está vinculado a outra conta.")
        return email

    def clean(self):
        dados = super().clean()
        if dados.get("email") and dados["email"] != self.pessoa.email:
            if not dados.get("senha_atual") or not self.pessoa.check_password(dados["senha_atual"]):
                self.add_error("senha_atual", "Informe a senha atual para alterar o e-mail.")
        return dados


class PedidoDeDisciplina(forms.Form):
    tipo = forms.ChoiceField(label="Pedido", choices=PedidoDisciplina.Tipo.choices)
    disciplina = forms.ModelChoiceField(queryset=Disciplina.objects.none())

    def __init__(self, professor, *args, **kwargs):
        self.professor = professor
        super().__init__(*args, **kwargs)
        self.fields["disciplina"].queryset = Disciplina.objects.filter(ativo=True)

    def clean(self):
        dados = super().clean()
        tipo, disciplina = dados.get("tipo"), dados.get("disciplina")
        if not tipo or not disciplina:
            return dados
        vinculo = Vinculo.objects.filter(usuario=self.professor, disciplina=disciplina).first()
        if tipo == PedidoDisciplina.Tipo.INCLUSAO and vinculo and vinculo.status == Vinculo.Status.APROVADO:
            self.add_error("disciplina", "Você já possui esta disciplina aprovada.")
        if tipo == PedidoDisciplina.Tipo.RETIRADA and (
            not vinculo or vinculo.status != Vinculo.Status.APROVADO
        ):
            self.add_error("disciplina", "Só é possível solicitar a retirada de uma disciplina aprovada.")
        if PedidoDisciplina.objects.filter(
            professor=self.professor, disciplina=disciplina, tipo=tipo,
            status=PedidoDisciplina.Status.PENDENTE,
        ).exists():
            self.add_error("disciplina", "Já existe um pedido pendente para esta disciplina.")
        return dados


class DecisaoDisciplina(forms.Form):
    status = forms.ChoiceField(label="Decisão", choices=[
        (PedidoDisciplina.Status.APROVADO, "Aprovar"),
        (PedidoDisciplina.Status.RECUSADO, "Recusar"),
    ])
    motivo = forms.CharField(label="Motivo da recusa", required=False, widget=forms.Textarea(attrs={"rows": 2}))

    def clean(self):
        dados = super().clean()
        if dados.get("status") == PedidoDisciplina.Status.RECUSADO and not dados.get("motivo", "").strip():
            self.add_error("motivo", "Informe o motivo da recusa.")
        return dados


class SolicitarRecuperacao(forms.Form):
    usuario = forms.CharField(label="Usuário", max_length=150)
    email = forms.EmailField(label="E-mail institucional")


class SenhaNova(SetPasswordForm):
    def clean_new_password1(self):
        senha = self.cleaned_data.get("new_password1")
        if senha:
            password_validation.validate_password(senha, self.user)
        return senha
