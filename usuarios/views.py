from functools import wraps

from django.contrib import messages
from django.contrib.auth import authenticate, login, logout
from django.contrib.auth.decorators import login_required
from django.core.exceptions import PermissionDenied
from django.db import IntegrityError, transaction
from django.http import Http404
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone
from django.views.decorators.cache import never_cache
from django.views.decorators.http import require_POST

from .forms import Analise, Cadastro, Entrada, NovaDisciplina
from .models import Disciplina, Usuario, Vinculo


def coordenacao(funcao):
    @login_required
    @wraps(funcao)
    def verificar(request, *args, **kwargs):
        if not request.user.coordenador:
            raise PermissionDenied
        return funcao(request, *args, **kwargs)
    return verificar


@never_cache
def acesso(request, perfil=None):
    if request.user.is_authenticated:
        return redirect("inicio")
    if perfil is None:
        return render(request, "acesso.html")
    if perfil not in Usuario.Perfil.values:
        raise Http404
    form = Entrada(request.POST if request.method == "POST" else None)
    if form.is_valid():
        nome, senha = form.cleaned_data["usuario"], form.cleaned_data["senha"]
        pessoa = authenticate(request, username=nome, password=senha)
        if pessoa and pessoa.perfil == perfil:
            login(request, pessoa)
            return redirect("inicio")
        aviso = "Confira o perfil, o usuário e a senha."
        # Só informamos o estado de uma conta inativa após comprovação da senha.
        inativo = Usuario.objects.filter(username=nome, perfil=perfil).exclude(status="ativa").first()
        if inativo and inativo.check_password(senha):
            aviso = f"Conta {inativo.get_status_display().lower()}. Consulte a coordenação."
        form.add_error(None, aviso)
    return render(request, "acesso.html", {"form": form, "perfil": Usuario.Perfil(perfil).label})


@require_POST
def sair(request):
    logout(request)
    return redirect("acesso")


def cadastro(request):
    if request.user.is_authenticated:
        return redirect("inicio")
    form = Cadastro(request.POST if request.method == "POST" else None)
    if form.is_valid():
        from notificacoes.servicos import criar_notificacao

        try:
            with transaction.atomic():
                professor = form.save()
                for disciplina in form.cleaned_data["disciplinas"]:
                    Vinculo.objects.create(usuario=professor, disciplina=disciplina)
                coordenador = Usuario.objects.filter(
                    perfil=Usuario.Perfil.COORDENADOR, status=Usuario.Status.ATIVA,
                ).first()
                if coordenador:
                    criar_notificacao(
                        destinatario=coordenador,
                        evento="cadastro_criado",
                        titulo="Novo cadastro de professor",
                        mensagem=f"{professor.nome_completo} solicitou acesso.",
                        referencia=f"cadastro:{professor.pk}",
                        chave_ocorrencia=f"cadastro:{professor.pk}:criado",
                    )
        except IntegrityError:
            form.add_error(None, "Usuário ou e-mail já cadastrado. Confira os dados.")
        else:
            messages.success(request, "Cadastro enviado. Aguarde a análise da coordenação.")
            return redirect("acesso")
    return render(request, "acesso.html", {"form": form, "cadastro": True})


@coordenacao
def cadastros(request):
    pessoas = Usuario.objects.filter(perfil="professor", status="pendente").order_by("date_joined")
    return render(request, "central/cadastros.html", {
        "pessoas": pessoas, "titulo": "Cadastros", "aba_ativa": "cadastros",
    })


@coordenacao
@transaction.atomic
def analisar(request, pk):
    pessoa = get_object_or_404(Usuario.objects.select_for_update(), pk=pk,
                               perfil="professor", status="pendente")
    vinculos = list(pessoa.vinculos.select_for_update().select_related("disciplina"))
    form = Analise(vinculos, request.POST if request.method == "POST" else None)
    if form.is_valid():
        from notificacoes.servicos import criar_notificacao

        agora = timezone.now()
        pessoa.status = form.cleaned_data["decisao"]
        pessoa.motivo_recusa = form.cleaned_data["motivo"] if pessoa.status == "recusada" else ""
        pessoa.data_decisao = agora
        pessoa.save(update_fields=["status", "data_decisao", "motivo_recusa"])
        estado_conta = "aprovado" if pessoa.status == Usuario.Status.ATIVA else "recusado"
        criar_notificacao(
            destinatario=pessoa,
            evento="cadastro_decidido",
            titulo="Decisão sobre o cadastro",
            mensagem=f"Seu cadastro foi {estado_conta} pela coordenação.",
            referencia=f"cadastro:{pessoa.pk}",
            chave_ocorrencia=f"cadastro:{pessoa.pk}:conta:{pessoa.status}",
        )
        for vinculo in vinculos:
            vinculo.status = form.cleaned_data[f"disciplina_{vinculo.pk}"]
            vinculo.data_decisao = agora
            vinculo.save(update_fields=["status", "data_decisao"])
            if vinculo.status:
                resultado = "aprovado" if vinculo.status == Vinculo.Status.APROVADO else "recusado"
                criar_notificacao(
                    destinatario=pessoa,
                    evento="disciplina_decidida",
                    titulo="Decisão sobre disciplina",
                    mensagem=f"Seu vínculo com {vinculo.disciplina.nome} foi {resultado}.",
                    referencia=f"disciplina:{vinculo.disciplina_id}",
                    chave_ocorrencia=f"vinculo:{vinculo.pk}:{vinculo.status}",
                )
        messages.success(request, "Decisões registradas.")
        return redirect("cadastros")
    return render(request, "formulario.html", {
        "titulo": "Analisar cadastro", "subtitulo": f"{pessoa.nome_completo} · {pessoa.email}",
        "form": form, "voltar": "cadastros", "acao": "Registrar decisões",
        "confirmacao": "Confirmar as decisões sobre a conta e as disciplinas?",
    })


@coordenacao
def disciplinas(request):
    form = NovaDisciplina(request.POST if request.method == "POST" else None)
    if form.is_valid():
        try:
            with transaction.atomic():
                form.save()
        except IntegrityError:
            form.add_error("codigo", "Código já utilizado.")
        else:
            messages.success(request, "Disciplina adicionada ao catálogo.")
            return redirect("central_disciplinas")
    return render(request, "central/disciplinas.html", {
        "form": form, "disciplinas": Disciplina.objects.filter(ativo=True), "titulo": "Disciplinas",
        "aba_ativa": "disciplinas",
    })


@coordenacao
def senhas(request):
    return render(request, "central/senhas.html", {
        "titulo": "Senhas", "aba_ativa": "senhas",
    })
