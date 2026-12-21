from django.db import IntegrityError, transaction
from django.urls import reverse

from .models import Notificacao


def criar_notificacao(destinatario, evento, titulo, mensagem, referencia, chave_ocorrencia):
    """Cria uma notificação idempotente por destinatário e ocorrência."""
    if not chave_ocorrencia or len(chave_ocorrencia) > 120:
        raise ValueError("A chave de ocorrência deve ter entre 1 e 120 caracteres.")
    if len(evento) > 40 or len(titulo) > 180 or len(referencia or "") > 80:
        raise ValueError("Um dos campos da notificação excede o limite permitido.")

    try:
        # O savepoint permite tratar somente a corrida de unicidade sem quebrar
        # a transação externa da mudança de estado que originou o aviso.
        with transaction.atomic():
            return Notificacao.objects.create(
                destinatario=destinatario,
                evento=evento,
                titulo=titulo,
                mensagem=mensagem,
                referencia=referencia or "",
                chave_ocorrencia=chave_ocorrencia,
            )
    except IntegrityError:
        existente = Notificacao.objects.filter(
            destinatario=destinatario, chave_ocorrencia=chave_ocorrencia,
        ).first()
        if existente:
            return existente
        raise


def destino_notificacao(notificacao):
    """Resolve apenas destinos internos compatíveis com o perfil destinatário."""
    tipo, separador, identificador = notificacao.referencia.partition(":")
    coordenador = notificacao.destinatario.coordenador
    if tipo == "solicitacao" and separador and identificador.isdecimal():
        if coordenador:
            from reservas.models import Solicitacao

            dono_id = Solicitacao.objects.filter(pk=int(identificador)).values_list(
                "usuario_id", flat=True,
            ).first()
            nome = "minhas_reservas" if dono_id == notificacao.destinatario_id else "central_reservas"
        else:
            nome = "minhas_reservas"
    elif tipo == "cadastro":
        nome = "cadastros" if coordenador else "inicio"
    elif tipo == "disciplina":
        nome = "disciplinas" if coordenador else "inicio"
    elif tipo == "recuperacao" and separador and identificador.isdecimal():
        nome = "central_senhas" if coordenador else "inicio"
    else:
        nome = "inicio"
    return reverse(nome)
