from django.apps import apps
from django.db import transaction
from django.utils import timezone

from .models import EventoReserva


def registrar(pedido, evento, mensagem, destinatario=None):
    registro = EventoReserva.objects.create(
        solicitacao=pedido, destinatario=destinatario or pedido.usuario,
        evento=evento, mensagem=mensagem,
    )
    if apps.is_installed("notificacoes"):
        entregar(registro)


def entregar(registro):
    # A entrega e a mudança de estado são confirmadas na mesma transação.
    from notificacoes.servicos import criar_notificacao

    criar_notificacao(
        destinatario=registro.destinatario, evento=registro.evento,
        titulo=f"Solicitação #{registro.solicitacao_id}", mensagem=registro.mensagem,
        referencia=f"solicitacao:{registro.solicitacao_id}",
        chave_ocorrencia=f"reserva:{registro.pk}",
    )
    registro.entregue_em = timezone.now()
    registro.save(update_fields=["entregue_em"])


def entregar_pendentes():
    if not apps.is_installed("notificacoes"):
        return 0
    total = 0
    pendentes = EventoReserva.objects.filter(entregue_em=None)
    for codigo in list(pendentes.values_list("pk", flat=True)):
        with transaction.atomic():
            registro = pendentes.select_for_update().filter(pk=codigo).first()
            if registro:
                entregar(registro)
                total += 1
    return total
