from datetime import datetime, timedelta
from functools import wraps

from django.db import transaction
from django.db.models import Q
from django.utils import timezone

from .eventos import registrar
from .models import Contraproposta, Ocupacao, Reserva


def atualizar_antes_de_consultar(funcao):
    @wraps(funcao)
    def consultar(request, *args, **kwargs):
        if request.user.is_authenticated:
            reconciliar()
        return funcao(request, *args, **kwargs)
    return consultar


def inicio(bloco):
    return timezone.make_aware(datetime.combine(bloco.data, bloco.hora_inicio))


def dentro_do_prazo(bloco, agora):
    return agora <= inicio(bloco) + timedelta(minutes=20)


def vencidos(limite, inclusivo=False):
    hora = "hora_inicio__lte" if inclusivo else "hora_inicio__lt"
    return Q(data__lt=limite.date()) | Q(data=limite.date(), **{hora: limite.time()})


def reconciliar():
    agora = timezone.localtime()
    filtro = (
        Q(status="pendente") & vencidos(agora - timedelta(minutes=20))
        | Q(status="aprovado") & vencidos(agora - timedelta(hours=1), inclusivo=True)
    )
    candidatos = Reserva.objects.filter(filtro)
    total = 0
    # Reaplicar o filtro após obter a trava impede efeitos duplicados em duas execuções.
    for codigo in list(candidatos.values_list("pk", flat=True)):
        with transaction.atomic():
            bloco = candidatos.select_for_update().filter(pk=codigo).first()
            if bloco:
                bloco.status = "expirado" if bloco.status == "pendente" else "concluido"
                bloco.save(update_fields=["status"])
                Ocupacao.objects.filter(reserva=bloco).delete()
                if bloco.status == "expirado":
                    registrar(bloco.solicitacao, "expiracao",
                              f"Expirou o horário de {bloco.data:%d/%m} às {bloco.hora_inicio:%H:%M}.")
                total += 1
    vencidas = Contraproposta.objects.filter(status="aguardando", prazo__lte=agora)
    for codigo in list(vencidas.values_list("pk", flat=True)):
        with transaction.atomic():
            proposta = vencidas.select_for_update().filter(pk=codigo).first()
            if proposta:
                proposta.status = "expirada"
                proposta.save(update_fields=["status"])
                registrar(proposta.solicitacao, "expiracao", f"Contraproposta #{codigo} expirada.")
                total += 1
    return total
