from datetime import timedelta
from functools import wraps
from hashlib import sha256
from secrets import token_urlsafe

from django.contrib import messages
from django.contrib.auth import authenticate, login, logout
from django.contrib.auth import update_session_auth_hash
from django.contrib.auth.forms import PasswordChangeForm
from django.contrib.auth.decorators import login_required
from django.core import signing
from django.core.exceptions import PermissionDenied, ValidationError
from django.db import IntegrityError, transaction
from django.db.models import Q
from django.http import Http404
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse
from django.utils import timezone
from django.views.decorators.cache import never_cache
from django.views.decorators.http import require_http_methods, require_POST

from reservas.gestao import cancelar_por_desativacao, disciplina_tem_reservas, impacto_professor

from .forms import (
    Analise, Cadastro, DecisaoDisciplina, Entrada, NovaDisciplina, PedidoDeDisciplina,
    Perfil, SenhaNova, SolicitarRecuperacao,
)
from .models import Disciplina, PedidoDisciplina, PedidoRecuperacaoSenha, Usuario, Vinculo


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
    busca = request.GET.get("q", "").strip()[:180]
    situacao = request.GET.get("status", "")
    pessoas = Usuario.objects.filter(perfil=Usuario.Perfil.PROFESSOR).order_by("nome_completo", "pk")
    if situacao in Usuario.Status.values:
        pessoas = pessoas.filter(status=situacao)
    if busca:
        pessoas = pessoas.filter(
            Q(nome_completo__icontains=busca)
            | Q(email__icontains=busca)
            | Q(username__icontains=busca)
        )
    return render(request, "central/cadastros.html", {
        "pessoas": pessoas, "titulo": "Cadastros", "aba_ativa": "cadastros",
        "busca": busca, "situacao": situacao, "estados": Usuario.Status.choices,
    })


@coordenacao
def detalhe_professor(request, pk):
    pessoa = get_object_or_404(
        Usuario.objects.filter(perfil=Usuario.Perfil.PROFESSOR).prefetch_related(
            "vinculos__disciplina", "pedidos_disciplinas__disciplina",
        ), pk=pk,
    )
    return render(request, "central/professor.html", {
        "pessoa": pessoa, "titulo": pessoa.nome_completo, "aba_ativa": "cadastros",
    })


@coordenacao
@require_http_methods(["GET", "POST"])
def desativar_professor(request, pk):
    professor = get_object_or_404(
        Usuario.objects.filter(perfil=Usuario.Perfil.PROFESSOR), pk=pk,
    )
    if professor.status != Usuario.Status.ATIVA:
        return redirect("central_professor", pk=professor.pk)
    blocos = list(impacto_professor(professor))
    esperados = sorted(bloco.pk for bloco in blocos)
    previa = signing.dumps([professor.pk, esperados], salt="desativacao-professor", compress=True)
    erro = ""
    if request.method == "POST":
        motivo = request.POST.get("motivo", "").strip()
        try:
            confirmado = signing.loads(request.POST.get("previa", ""), salt="desativacao-professor", max_age=900)
            if confirmado != [professor.pk, esperados]:
                raise signing.BadSignature
            if not motivo:
                raise ValueError("Informe o motivo da desativação.")
            with transaction.atomic():
                pessoa = Usuario.objects.select_for_update().get(pk=professor.pk)
                if pessoa.status != Usuario.Status.ATIVA:
                    raise ValidationError("A conta já foi alterada. Atualize a lista de professores.")
                cancelar_por_desativacao(request.user, pessoa, esperados)
                agora = timezone.now()
                pessoa.status = Usuario.Status.DESATIVADA
                pessoa.desativado_em = agora
                pessoa.motivo_desativacao = motivo
                pessoa.save(update_fields=["status", "desativado_em", "motivo_desativacao"])
                from notificacoes.servicos import criar_notificacao

                criar_notificacao(
                    destinatario=pessoa, evento="conta_desativada",
                    titulo="Conta desativada",
                    mensagem="A coordenação desativou sua conta. As reservas futuras elegíveis foram canceladas.",
                    referencia=f"cadastro:{pessoa.pk}",
                    chave_ocorrencia=f"conta:{pessoa.pk}:desativada:{agora:%Y%m%d%H%M%S%f}",
                )
            messages.success(request, "Conta desativada. O histórico foi preservado.")
            return redirect("central_professor", pk=professor.pk)
        except signing.BadSignature:
            erro = "O impacto mudou ou a confirmação expirou. Revise os dados e tente novamente."
        except ValueError as falha:
            erro = str(falha)
        except ValidationError as falha:
            erro = " ".join(falha.messages)
    return render(request, "central/desativar_professor.html", {
        "pessoa": professor, "blocos": blocos, "previa": previa,
        "erro": erro, "titulo": "Desativar professor", "aba_ativa": "cadastros",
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
            return redirect("disciplinas")
    return render(request, "central/disciplinas.html", {
        "form": form, "disciplinas": Disciplina.objects.filter(ativo=True),
        "pedidos": PedidoDisciplina.objects.filter(status=PedidoDisciplina.Status.PENDENTE)
        .select_related("professor", "disciplina"), "titulo": "Disciplinas",
        "aba_ativa": "disciplinas",
    })


@coordenacao
@require_POST
@transaction.atomic
def desativar_disciplina(request, pk):
    _vinculos_travados = list(Vinculo.objects.select_for_update().filter(
        disciplina_id=pk, status=Vinculo.Status.APROVADO,
    ).order_by("pk").values_list("pk", flat=True))
    disciplina = get_object_or_404(Disciplina.objects.select_for_update(), pk=pk, ativo=True)
    if disciplina_tem_reservas(disciplina):
        messages.error(request, "Não é possível desativar a disciplina enquanto houver reservas futuras vinculadas.")
        return redirect("disciplinas")
    disciplina.ativo = False
    disciplina.save(update_fields=["ativo"])
    messages.success(request, "Disciplina desativada. Os vínculos e registros históricos foram preservados.")
    return redirect("disciplinas")


@login_required
@require_http_methods(["GET", "POST"])
@transaction.atomic
def pedir_disciplina(request):
    pessoa = Usuario.objects.select_for_update().get(pk=request.user.pk)
    form = PedidoDeDisciplina(pessoa, request.POST if request.method == "POST" else None)
    if form.is_valid():
        PedidoDisciplina.objects.create(
            professor=pessoa, disciplina=form.cleaned_data["disciplina"], tipo=form.cleaned_data["tipo"],
        )
        messages.success(request, "Pedido enviado à coordenação.")
        return redirect("perfil")
    return render(request, "usuarios/pedidos_disciplina.html", {
        "form": form, "pedidos": pessoa.pedidos_disciplinas.select_related("disciplina"),
        "titulo": "Pedir disciplina",
    })


@coordenacao
@require_http_methods(["GET", "POST"])
@transaction.atomic
def analisar_pedido_disciplina(request, pk):
    pedido = get_object_or_404(
        PedidoDisciplina.objects.select_for_update().select_related("professor", "disciplina"),
        pk=pk, status=PedidoDisciplina.Status.PENDENTE,
    )
    form = DecisaoDisciplina(request.POST if request.method == "POST" else None)
    erro = ""
    if form.is_valid():
        vinculo = None
        if pedido.tipo == PedidoDisciplina.Tipo.RETIRADA:
            vinculo = Vinculo.objects.select_for_update().filter(
                usuario=pedido.professor, disciplina=pedido.disciplina,
            ).first()
        disciplina = Disciplina.objects.select_for_update().get(pk=pedido.disciplina_id)
        if form.cleaned_data["status"] == PedidoDisciplina.Status.APROVADO:
            if pedido.tipo == PedidoDisciplina.Tipo.RETIRADA:
                if not vinculo or vinculo.status != Vinculo.Status.APROVADO:
                    erro = "O vínculo aprovado não está mais disponível."
                elif disciplina_tem_reservas(disciplina):
                    erro = "Há reservas futuras vinculadas. Não é possível aprovar a retirada agora."
            elif not disciplina.ativo:
                erro = "A disciplina foi desativada e não pode ser aprovada para inclusão."
        if not erro:
            agora = timezone.now()
            status = form.cleaned_data["status"]
            if status == PedidoDisciplina.Status.APROVADO:
                vinculo, criado = Vinculo.objects.get_or_create(
                    usuario=pedido.professor, disciplina=disciplina,
                    defaults={"status": Vinculo.Status.APROVADO, "data_decisao": agora},
                )
                if not criado:
                    vinculo.status = (
                        Vinculo.Status.RETIRADO
                        if pedido.tipo == PedidoDisciplina.Tipo.RETIRADA else Vinculo.Status.APROVADO
                    )
                    vinculo.data_decisao = agora
                    vinculo.retirado_em = agora if pedido.tipo == PedidoDisciplina.Tipo.RETIRADA else None
                    vinculo.save(update_fields=["status", "data_decisao", "retirado_em"])
            pedido.status = status
            pedido.decidido_em = agora
            pedido.decidido_por = request.user
            pedido.motivo = form.cleaned_data["motivo"].strip()
            pedido.save(update_fields=["status", "decidido_em", "decidido_por", "motivo"])
            from notificacoes.servicos import criar_notificacao

            resultado = "aprovado" if status == PedidoDisciplina.Status.APROVADO else "recusado"
            criar_notificacao(
                destinatario=pedido.professor, evento="pedido_disciplina_decidido",
                titulo="Pedido de disciplina analisado",
                mensagem=f"O pedido de {pedido.get_tipo_display().lower()} de {disciplina.nome} foi {resultado}."
                + (f" Motivo: {pedido.motivo}" if pedido.motivo else ""),
                referencia=f"disciplina:{disciplina.pk}",
                chave_ocorrencia=f"pedido-disciplina:{pedido.pk}:{status}",
            )
            messages.success(request, "Pedido de disciplina analisado.")
            return redirect("disciplinas")
    return render(request, "central/pedido_disciplina.html", {
        "form": form, "pedido": pedido, "erro": erro,
        "titulo": "Analisar pedido de disciplina", "aba_ativa": "disciplinas",
    })


@coordenacao
def senhas(request):
    return render(request, "central/senhas.html", {
        "titulo": "Senhas", "aba_ativa": "senhas",
        "pedidos": PedidoRecuperacaoSenha.objects.filter(status=PedidoRecuperacaoSenha.Status.PENDENTE)
        .select_related("professor"),
    })


@coordenacao
@require_POST
@transaction.atomic
def autorizar_recuperacao(request, pk):
    pedido = get_object_or_404(
        PedidoRecuperacaoSenha.objects.select_for_update().select_related("professor"),
        pk=pk, status=PedidoRecuperacaoSenha.Status.PENDENTE,
    )
    if pedido.professor.status != Usuario.Status.ATIVA:
        messages.error(request, "A conta não está ativa e não pode receber recuperação de senha.")
        return redirect("central_senhas")
    agora = timezone.now()
    token = token_urlsafe(32)
    pedido.status = PedidoRecuperacaoSenha.Status.AUTORIZADO
    pedido.autorizado_em = agora
    pedido.autorizado_por = request.user
    pedido.expira_em = agora + timedelta(minutes=30)
    pedido.token_hash = sha256(token.encode("utf-8")).hexdigest()
    pedido.save(update_fields=["status", "autorizado_em", "autorizado_por", "expira_em", "token_hash"])
    endereco = request.build_absolute_uri(reverse("redefinir_senha")) + f"?token={token}"
    resposta = render(request, "central/senhas.html", {
        "titulo": "Senhas", "aba_ativa": "senhas", "pedidos": PedidoRecuperacaoSenha.objects.filter(
            status=PedidoRecuperacaoSenha.Status.PENDENTE,
        ).select_related("professor"), "link_temporario": endereco,
        "professor_autorizado": pedido.professor,
    })
    resposta["Cache-Control"] = "no-store"
    resposta["Referrer-Policy"] = "no-referrer"
    return resposta


@never_cache
@require_http_methods(["GET", "POST"])
def solicitar_recuperacao(request):
    form = SolicitarRecuperacao(request.POST if request.method == "POST" else None)
    enviado = False
    if form.is_valid():
        email = form.cleaned_data["email"].strip().lower()
        pessoa = Usuario.objects.filter(
            username=form.cleaned_data["usuario"], email__iexact=email,
            perfil=Usuario.Perfil.PROFESSOR, status=Usuario.Status.ATIVA,
        ).first()
        if pessoa:
            with transaction.atomic():
                pessoa = Usuario.objects.select_for_update().get(pk=pessoa.pk)
                agora = timezone.now()
                PedidoRecuperacaoSenha.objects.filter(
                    professor=pessoa, status=PedidoRecuperacaoSenha.Status.AUTORIZADO,
                    expira_em__lte=agora,
                ).update(status=PedidoRecuperacaoSenha.Status.EXPIRADO, token_hash="")
                pendente = PedidoRecuperacaoSenha.objects.filter(
                    professor=pessoa,
                    status__in=[PedidoRecuperacaoSenha.Status.PENDENTE, PedidoRecuperacaoSenha.Status.AUTORIZADO],
                ).exists()
                if not pendente:
                    pedido = PedidoRecuperacaoSenha.objects.create(professor=pessoa)
                    coordenador = Usuario.objects.filter(
                        perfil=Usuario.Perfil.COORDENADOR, status=Usuario.Status.ATIVA,
                    ).first()
                    if coordenador:
                        from notificacoes.servicos import criar_notificacao

                        criar_notificacao(
                            destinatario=coordenador, evento="recuperacao_solicitada",
                            titulo="Solicitação de recuperação de senha",
                            mensagem=f"{pessoa.nome_completo} solicitou autorização para redefinir a senha.",
                            referencia=f"recuperacao:{pedido.pk}",
                            chave_ocorrencia=f"recuperacao:{pedido.pk}:solicitada",
                        )
        enviado = True
        form = SolicitarRecuperacao()
    return render(request, "usuarios/recuperar.html", {"form": form, "enviado": enviado, "titulo": "Recuperar senha"})


@never_cache
@require_http_methods(["GET", "POST"])
def redefinir_senha(request):
    token = request.POST.get("token", "") if request.method == "POST" else request.GET.get("token", "")
    digest = sha256(token.encode("utf-8")).hexdigest() if token else ""
    consulta = PedidoRecuperacaoSenha.objects.filter(
        token_hash=digest, status=PedidoRecuperacaoSenha.Status.AUTORIZADO,
        expira_em__gt=timezone.now(),
    ).select_related("professor")
    pedido = consulta.first()
    if not pedido:
        return render(request, "usuarios/redefinir_senha.html", {"valido": False, "titulo": "Redefinir senha"}, status=410)
    form = SenhaNova(pedido.professor, request.POST if request.method == "POST" else None)
    if request.method == "POST" and form.is_valid():
        with transaction.atomic():
            pedido = get_object_or_404(
                PedidoRecuperacaoSenha.objects.select_for_update().select_related("professor"),
                pk=pedido.pk, token_hash=digest, status=PedidoRecuperacaoSenha.Status.AUTORIZADO,
                expira_em__gt=timezone.now(),
            )
            form = SenhaNova(pedido.professor, request.POST)
            if form.is_valid():
                form.save()
                pedido.status = PedidoRecuperacaoSenha.Status.USADO
                pedido.consumido_em = timezone.now()
                pedido.token_hash = ""
                pedido.save(update_fields=["status", "consumido_em", "token_hash"])
                from notificacoes.servicos import criar_notificacao

                criar_notificacao(
                    destinatario=pedido.professor, evento="senha_redefinida",
                    titulo="Senha redefinida", mensagem="Sua senha foi alterada por um link de recuperação autorizado.",
                    referencia=f"cadastro:{pedido.professor_id}",
                    chave_ocorrencia=f"recuperacao:{pedido.pk}:usada",
                )
                messages.success(request, "Senha redefinida. Entre com a nova senha.")
                return redirect("acesso")
    resposta = render(request, "usuarios/redefinir_senha.html", {
        "form": form, "valido": True, "token": token, "titulo": "Redefinir senha",
    })
    resposta["Cache-Control"] = "no-store"
    resposta["Referrer-Policy"] = "no-referrer"
    return resposta


@login_required
@require_http_methods(["GET", "POST"])
def perfil(request):
    form = Perfil(request.user, request.POST if request.method == "POST" else None, instance=request.user)
    if form.is_valid():
        try:
            with transaction.atomic():
                form.save()
        except IntegrityError:
            form.add_error("email", "Este e-mail já está vinculado a outra conta.")
        else:
            messages.success(request, "Perfil atualizado.")
            return redirect("perfil")
    return render(request, "usuarios/perfil.html", {
        "form": form, "pedidos": request.user.pedidos_disciplinas.select_related("disciplina"),
        "titulo": "Meu perfil",
    })


@login_required
@require_http_methods(["GET", "POST"])
def alterar_senha(request):
    form = PasswordChangeForm(request.user, request.POST or None)
    if form.is_valid():
        form.save()
        update_session_auth_hash(request, request.user)
        messages.success(request, "Senha alterada.")
        return redirect("perfil")
    return render(request, "usuarios/alterar_senha.html", {"form": form, "titulo": "Alterar senha"})
