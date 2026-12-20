"""Consultas compartilhadas pelos painéis e pelos relatórios do ReservaLab."""
from datetime import datetime, time, timedelta

from django.core.exceptions import PermissionDenied, ValidationError
from django.utils import timezone

from laboratorios.models import Laboratorio
from .models import Bloqueio, Contraproposta, DataIndisponivel, Ocupacao, PeriodoLetivo, Reserva
from .prazos import inicio, reconciliar


def periodo_atual(dia=None):
    dia = dia or timezone.localdate()
    return PeriodoLetivo.objects.filter(ativo=True, inicio__lte=dia, fim__gte=dia).first()


def consultar(pessoa, *, geral=False, de=None, ate=None, laboratorio=None, professor=None,
              disciplina=None, situacao=None):
    if not pessoa.is_active or (geral and not pessoa.coordenador):
        raise PermissionDenied
    if de and ate and de > ate:
        raise ValidationError("Intervalo inválido.")
    reconciliar()
    blocos = Reserva.objects.select_related("solicitacao", "laboratorio")
    if not geral:
        blocos = blocos.filter(solicitacao__usuario=pessoa)
    filtros = {"data__gte": de, "data__lte": ate, "laboratorio": laboratorio, "status": situacao,
               "solicitacao__usuario": professor, "solicitacao__disciplina": disciplina}
    return blocos.filter(**{k: v for k, v in filtros.items() if v is not None}).order_by(
        "data", "hora_inicio", "laboratorio_id", "pk")


def propostas_pendentes(pessoa):
    if not pessoa.is_active:
        raise PermissionDenied
    reconciliar()
    return Contraproposta.objects.filter(solicitacao__usuario=pessoa, status="aguardando").order_by("prazo")


def urgentes(gestor):
    agora = timezone.localtime()
    pendentes = consultar(gestor, geral=True, de=agora.date(), ate=agora.date(), situacao="pendente")
    return [b for b in pendentes if inicio(b) - timedelta(hours=1) <= agora <= inicio(b) + timedelta(minutes=20)]


def disponibilidade_agora(gestor):
    if not gestor.coordenador:
        raise PermissionDenied
    reconciliar()
    agora = timezone.localtime()
    estados = dict.fromkeys(Laboratorio.objects.filter(ativo=True).values_list("pk", flat=True), "fechado")
    if (agora.weekday() == 6 or not 7 <= agora.hour < 22 or not periodo_atual()
            or DataIndisponivel.objects.filter(periodo__ativo=True, data=agora.date()).exists()):
        return estados
    estados = dict.fromkeys(estados, "livre")
    registros = Ocupacao.objects.filter(laboratorio_id__in=estados, data=agora.date(),
                                        hora_inicio=time(agora.hour)).select_related("reserva")
    for item in registros:
        estados[item.laboratorio_id] = ("bloqueado" if item.bloqueio_id else
                                        "pendente" if item.reserva.status == "pendente" else "ocupado")
    return estados


def utilizacao(gestor, de, ate, laboratorio=None):
    """Conta cada hora elegível uma vez mesmo se dois períodos cobrirem o mesmo dia."""
    blocos = consultar(gestor, geral=True, de=de, ate=ate, laboratorio=laboratorio)
    usados = set(blocos.filter(status__in=["aprovado", "concluido"]).values_list(
        "laboratorio_id", "data", "hora_inicio"))
    salas = Laboratorio.objects.all()
    if laboratorio is not None:
        salas = salas.filter(pk=getattr(laboratorio, "pk", laboratorio))
    salas = list(salas)
    dias = set()
    for periodo in PeriodoLetivo.objects.filter(ativo=True, inicio__lte=ate, fim__gte=de):
        primeiro, ultimo = max(de, periodo.inicio), min(ate, periodo.fim)
        dias.update(primeiro + timedelta(days=i) for i in range((ultimo - primeiro).days + 1))
    dias.difference_update(DataIndisponivel.objects.filter(
        periodo__ativo=True, data__range=(de, ate)).values_list("data", flat=True))
    bloqueados = set()
    intervalo = (timezone.make_aware(datetime.combine(de, time.min)), timezone.make_aware(datetime.combine(ate, time.max)))
    for item in Bloqueio.objects.filter(inicio__range=intervalo, laboratorio__in=salas):
        if item.ativo or (item.liberado_em and item.liberado_em > item.inicio):
            instante = timezone.localtime(item.inicio)
            bloqueados.add((item.laboratorio_id, instante.date(), instante.time()))
    capacidade = ocupados = 0
    for dia in dias:
        if dia.weekday() == 6:
            continue
        for hora in range(7, 22):
            instante = timezone.make_aware(datetime.combine(dia, time(hora)))
            for lab in salas:
                if lab.ativado_em and lab.ativado_em > instante:
                    continue
                if not lab.ativo and (not lab.desativado_em or lab.desativado_em <= instante):
                    continue
                chave = lab.pk, dia, instante.time()
                if chave not in bloqueados:
                    capacidade += 1
                    ocupados += chave in usados
    return {"capacidade": capacidade, "ocupados": ocupados,
            "percentual": round(ocupados * 100 / capacidade, 2) if capacidade else None}
