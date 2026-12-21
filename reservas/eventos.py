from django.db import transaction
from django.utils import timezone

from notificacoes import servicos
from .models import EventoReserva


@transaction.atomic
def registrar(pedido, evento, mensagem, destinatario=None):
    registro = EventoReserva.objects.create(
        solicitacao=pedido, destinatario=destinatario or pedido.usuario,
        evento=evento, mensagem=mensagem,
    )
    entregar(registro)


def entregar(registro):
    # A entrega e a mudança de estado são confirmadas na mesma transação.
    servicos.criar_notificacao(
        destinatario=registro.destinatario, evento=registro.evento,
        titulo=f"Solicitação #{registro.solicitacao_id}", mensagem=registro.mensagem,
        referencia=f"solicitacao:{registro.solicitacao_id}",
        chave_ocorrencia=f"reserva:{registro.pk}",
    )
    registro.entregue_em = timezone.now()
    registro.save(update_fields=["entregue_em"])


def entregar_pendentes():
    """Processa eventos salvos antes da instalação de notificações."""
    total = 0
    pendentes = EventoReserva.objects.filter(entregue_em=None)
    for codigo in list(pendentes.values_list("pk", flat=True)):
        with transaction.atomic():
            registro = pendentes.select_for_update().filter(pk=codigo).first()
            if registro:
                entregar(registro)
                total += 1
    return total
