from django.core.exceptions import PermissionDenied, ValidationError
from django.db import transaction
from django.db.models import Q
from django.utils import timezone

from usuarios.models import Usuario, Vinculo
from .eventos import registrar
from .models import Contraproposta, Ocupacao, Reserva, Solicitacao
from .prazos import dentro_do_prazo, inicio, reconciliar
from .servicos import _travar_laboratorios, limites, validar_horarios

ATIVOS = ("pendente", "aprovado")


def conferir_dono(pessoa, pedido):
    if not pessoa.is_active or (pessoa.pk != pedido.usuario_id and not pessoa.coordenador):
        raise PermissionDenied


def conferir_disciplina(autor, disciplina):
    if not autor.is_active or not Vinculo.objects.select_for_update().filter(
        usuario=autor, disciplina=disciplina, status="aprovado", disciplina__ativo=True,
    ).exists():
        raise ValidationError("Confira a conta e o vínculo ativo com a disciplina.")


def avisar_coordenacao(pedido, evento, mensagem):
    gestor = Usuario.objects.get(coordenacao_ativa=1)
    if pedido.usuario_id != gestor.pk:
        registrar(pedido, evento, mensagem, gestor)


def encerrar(blocos, agora, motivo, evento="cancelamento"):
    """O chamador mantém as travas dos laboratórios e dos blocos até gravar os eventos."""
    for bloco in blocos:
        if bloco.status not in ATIVOS or not dentro_do_prazo(bloco, agora):
            raise ValidationError("A situação ou o prazo do bloco mudou. Atualize a seleção.")
        bloco.status = "cancelado"
        bloco.motivo_cancelamento = motivo
        bloco.cancelada_em = agora
        bloco.save(update_fields=["status", "motivo_cancelamento", "cancelada_em"])
        Ocupacao.objects.filter(reserva=bloco).delete()
        if evento:
            registrar(bloco.solicitacao, evento, f"Cancelado · {bloco} · {motivo}".rstrip(" ·"))


def alcance(bloco, escopo):
    consulta = Reserva.objects.filter(status__in=ATIVOS, solicitacao__usuario_id=bloco.solicitacao.usuario_id)
    if escopo == "bloco":
        return consulta.filter(pk=bloco.pk)
    if not bloco.solicitacao.programacao_id or escopo not in ("dia", "futuras"):
        raise ValidationError("Escopo de cancelamento inválido.")
    consulta = consulta.filter(solicitacao__programacao_id=bloco.solicitacao.programacao_id)
    if escopo == "dia":
        return consulta.filter(data=bloco.data)
    return consulta


def cancelar(pessoa, bloco, escopo, motivo="", esperados=None):
    conferir_dono(pessoa, bloco.solicitacao)
    reconciliar()
    with transaction.atomic():
        dono = Usuario.objects.select_for_update().get(pk=bloco.solicitacao.usuario_id)
        consulta = alcance(bloco, escopo)
        _travar_laboratorios(set(consulta.values_list("laboratorio_id", flat=True)))
        travados = list(consulta.select_for_update().order_by("pk"))
        agora = timezone.localtime()
        permitidos = [b for b in travados if dentro_do_prazo(b, agora)]
        if not permitidos or (esperados is not None and {b.pk for b in permitidos} != set(esperados)):
            raise ValidationError("A seleção mudou ou o prazo de 20 minutos terminou. Confira os horários.")
        encerrar(permitidos, agora, motivo.strip())
        if pessoa.pk == dono.pk:
            avisar_coordenacao(bloco.solicitacao, "cancelamento", f"{dono.nome_completo} cancelou {len(permitidos)} bloco(s).")
        if escopo == "futuras":
            pendentes = Contraproposta.objects.select_for_update().filter(
                solicitacao__programacao_id=bloco.solicitacao.programacao_id, status="aguardando")
            for proposta in pendentes:
                proposta.status = "cancelada"
                proposta.respondida_em = agora
                proposta.save(update_fields=["status", "respondida_em"])
                registrar(proposta.solicitacao, "cancelamento", "A programação e sua contraproposta foram canceladas.")
        return len(permitidos)


def editar(pessoa, bloco, laboratorio, data, hora, disciplina, turma, descricao_atividade,
           justificativa_dois_labs=""):
    conferir_dono(pessoa, bloco.solicitacao)
    reconciliar()
    with transaction.atomic():
        original = bloco.solicitacao
        autor = Usuario.objects.select_for_update().get(pk=original.usuario_id)
        salas = _travar_laboratorios({bloco.laboratorio_id, laboratorio.pk})
        atual = Reserva.objects.select_for_update().get(pk=bloco.pk)
        agora = timezone.localtime()
        if atual.status not in ATIVOS or inicio(atual) < agora or atual.status != bloco.status:
            raise ValidationError("Só é possível editar um horário futuro que ainda esteja ativo.")
        if original.programacao_id and autor.pk != pessoa.pk:
            raise ValidationError("Envie uma contraproposta para alterar uma programação de outro professor.")
        conferir_disciplina(autor, disciplina)
        periodo = original.programacao.periodo if original.programacao_id else None
        if periodo:
            quantidade = Reserva.objects.filter(
                solicitacao__programacao=original.programacao, data=data, status__in=ATIVOS,
            ).exclude(pk=bloco.pk).count()
            if quantidade >= limites().max_periodicos:
                raise ValidationError("A alteração excede o limite diário da programação.")
        duplo = validar_horarios(autor, [(laboratorio.pk, data, hora)], agora, periodo, [atual.pk])
        if duplo and not justificativa_dois_labs.strip():
            raise ValidationError("Justifique o uso de dois laboratórios simultâneos.")
        if not turma.strip() or not descricao_atividade.strip():
            raise ValidationError("Informe a turma e a atividade.")
        # Uma nova versão mantém os dados acadêmicos e os demais blocos intactos.
        estado = atual.status if pessoa.coordenador else "pendente"
        if autor.coordenador:
            estado = "aprovado"
        encerrar([atual], agora, "Substituído por edição", evento=None)
        pedido = Solicitacao.objects.create(
            usuario=autor, disciplina=disciplina, nome_professor=autor.nome_completo, nome_disciplina=disciplina.nome,
            turma=turma, descricao_atividade=descricao_atividade, justificativa_dois_labs=justificativa_dois_labs,
            programacao=original.programacao,
        )
        dados = dict(laboratorio=salas[laboratorio.pk], data=data, hora_inicio=hora)
        novo = Reserva.objects.create(
            **dados, solicitacao=pedido, anterior=atual, status=estado, nome_laboratorio=str(salas[laboratorio.pk]),
            data_decisao=agora if estado == "aprovado" else None,
        )
        Ocupacao.objects.create(**dados, reserva=novo)
        resumo = f"Alteração de {atual} para {novo} · {novo.get_status_display()}."
        registrar(pedido, "edicao", resumo)
        if not pessoa.coordenador:
            avisar_coordenacao(pedido, "edicao", resumo)
        return novo


def futuras(agora=None):
    agora = agora or timezone.localtime()
    return Reserva.objects.filter(
        Q(data__gt=agora.date()) | Q(data=agora.date(), hora_inicio__gte=agora.time()), status__in=ATIVOS,
    )


def impacto_professor(professor):
    return futuras().filter(solicitacao__usuario=professor).order_by("data", "hora_inicio", "pk")


def disciplina_tem_reservas(disciplina):
    return futuras().filter(solicitacao__disciplina=disciplina).exists()


@transaction.atomic
def cancelar_por_desativacao(gestor, professor, esperados):
    """Chamar na transação de desativação de conta após confirmar os IDs da prévia."""
    if not gestor.coordenador or professor.perfil != "professor":
        raise PermissionDenied
    Usuario.objects.select_for_update().get(pk=professor.pk)
    consulta = impacto_professor(professor)
    _travar_laboratorios(set(consulta.values_list("laboratorio_id", flat=True)))
    blocos = list(consulta.select_for_update().order_by("pk"))
    if {b.pk for b in blocos} != set(esperados):
        raise ValidationError("As reservas futuras mudaram. Revise o impacto.")
    encerrar(blocos, timezone.localtime(), "Desativação da conta", "desativacao")
    return len(blocos)
