from collections import Counter
from datetime import datetime, timedelta

from django.core.exceptions import PermissionDenied, ValidationError
from django.db import transaction
from django.utils import timezone

from usuarios.models import Usuario
from .eventos import registrar
from .gestao import ATIVOS, avisar_coordenacao, conferir_disciplina, encerrar
from .models import (Contraproposta, DataIndisponivel, ItemProposta, Ocupacao, PadraoSemanal,
                     PeriodoLetivo, Programacao, Reserva)
from .prazos import inicio, reconciliar
from .servicos import _travar_laboratorios, limites, solicitar, validar_horarios


def instante(item):
    return timezone.make_aware(datetime.combine(item[1], item[2]))


def previa(periodo, de, ate, dias, laboratorios, horas, ignorar=()):
    hoje = timezone.localdate()
    if not periodo.ativo or not max(hoje, periodo.inicio) <= de <= ate <= periodo.fim:
        raise ValidationError("Escolha datas a partir de hoje dentro do período letivo selecionado.")
    if len(laboratorios) > 2:
        raise ValidationError("Escolha no máximo dois laboratórios.")
    if len(laboratorios) * len(horas) > limites().max_periodicos:
        raise ValidationError("O padrão excede o limite diário para reservas periódicas.")
    indisponiveis = dict(DataIndisponivel.objects.filter(
        periodo__ativo=True, data__range=(de, ate)).values_list("data", "descricao"))
    ocupados = set(Ocupacao.objects.filter(
        laboratorio__in=laboratorios, data__range=(de, ate), hora_inicio__in=horas,
    ).exclude(reserva_id__in=ignorar).values_list("laboratorio_id", "data", "hora_inicio"))
    disponiveis, conflitos = {}, []
    agora = timezone.localtime()
    for indice in range((ate - de).days + 1):
        dia = de + timedelta(days=indice)
        if dia.weekday() not in dias:
            continue
        if dia in indisponiveis:
            conflitos.append(f"{dia:%d/%m/%Y} · {indisponiveis[dia]}")
            continue
        for lab in laboratorios:
            for hora in horas:
                item = (lab.pk, dia, hora)
                texto = f"{dia:%d/%m/%Y} · {lab} · {hora:%H:%M}"
                if item in ocupados or instante(item) < agora:
                    conflitos.append(f"{texto} · ocupado ou passado")
                else:
                    disponiveis[f"{lab.pk}-{dia}-{hora.hour}"] = (texto, item)
    return disponiveis, conflitos


@transaction.atomic
def programar(autor, periodo, de, ate, itens, **atividade):
    periodo = PeriodoLetivo.objects.select_for_update().get(pk=periodo.pk)
    if not periodo.inicio <= de <= ate <= periodo.fim or any(not de <= dia <= ate for _, dia, _ in itens):
        raise ValidationError("O intervalo está fora do período letivo.")
    serie = Programacao.objects.create(periodo=periodo, inicio=de, fim=ate)
    # Solicitar obtém as travas do professor e dos laboratórios antes das FKs do padrão.
    pedido = solicitar(autor, itens, programacao=serie, **atividade)
    padroes = {(lab, dia.weekday(), hora) for lab, dia, hora in itens}
    PadraoSemanal.objects.bulk_create([
        PadraoSemanal(programacao=serie, laboratorio_id=lab, dia_semana=dia, hora_inicio=hora)
        for lab, dia, hora in sorted(padroes)
    ])
    return pedido


def conferir_alteracao(pedido, autor, itens, agora, ignorar=(), motivo=""):
    periodo = pedido.programacao.periodo
    conferir_disciplina(autor, pedido.disciplina)
    duplo = validar_horarios(autor, itens, agora, periodo, ignorar)
    if duplo and not (pedido.justificativa_dois_labs.strip() or motivo.strip()):
        raise ValidationError("Justifique os dois laboratórios simultâneos.")
    quantidades = Counter(dia for _, dia, _ in itens)
    preservados = Reserva.objects.filter(
        solicitacao__programacao=pedido.programacao, status__in=ATIVOS, data__in=quantidades,
    ).exclude(pk__in=ignorar)
    quantidades.update(preservados.values_list("data", flat=True))
    if max(quantidades.values()) > limites().max_periodicos:
        raise ValidationError("Os horários preservados e os novos excedem o limite diário.")


def confirmar_itens(pedido, salas, itens, agora):
    for lab, dia, hora in sorted(itens):
        dados = dict(laboratorio=salas[lab], data=dia, hora_inicio=hora)
        bloco = Reserva.objects.create(**dados, solicitacao=pedido, status="aprovado",
                                       data_decisao=agora, nome_laboratorio=str(salas[lab]))
        Ocupacao.objects.create(**dados, reserva=bloco)


def propor(gestor, pedido, originais, itens, motivo, horas=24):
    if not gestor.coordenador:
        raise PermissionDenied
    if not pedido.programacao_id or not originais or not itens or not motivo.strip() or not 1 <= horas <= 24:
        raise ValidationError("Revise os blocos, a justificativa e o prazo de até 24 horas.")
    reconciliar()
    with transaction.atomic():
        autor = Usuario.objects.select_for_update().get(pk=pedido.usuario_id)
        consulta = pedido.reservas.filter(pk__in=originais, status__in=ATIVOS)
        salas = _travar_laboratorios(set(consulta.values_list("laboratorio_id", flat=True)) | {i[0] for i in itens})
        anteriores = list(consulta.select_for_update().order_by("pk"))
        agora = timezone.localtime()
        if len(anteriores) != len(originais) or any(inicio(b) <= agora for b in anteriores):
            raise ValidationError("Os blocos originais mudaram ou já começaram.")
        conferir_alteracao(pedido, autor, itens, agora, originais, motivo)
        prazo = min(agora + timedelta(hours=horas), min(map(inicio, anteriores)), min(map(instante, itens)))
        if prazo <= agora:
            raise ValidationError("O primeiro horário afetado já começou.")
        propria = gestor.pk == autor.pk
        encerrar(anteriores, agora, "Substituição da programação · " + motivo, evento=None)
        if propria:
            confirmar_itens(pedido, salas, itens, agora)
            registrar(pedido, "edicao", "Programação própria atualizada. " + motivo)
            return
        proposta = Contraproposta.objects.create(solicitacao=pedido, justificativa=motivo, prazo=prazo)
        proposta.substituidos.set(anteriores)
        ItemProposta.objects.bulk_create([
            ItemProposta(proposta=proposta, laboratorio=salas[lab], nome_laboratorio=str(salas[lab]),
                         data=dia, hora_inicio=hora) for lab, dia, hora in itens
        ])
        registrar(pedido, "contraproposta", f"Confira os novos horários até {prazo:%d/%m %H:%M}. {motivo}")
        return proposta


def responder(pessoa, proposta, resposta, justificativa=""):
    if pessoa.pk != proposta.solicitacao.usuario_id or not pessoa.is_active:
        raise PermissionDenied
    if resposta not in ("aceita", "recusada"):
        raise ValidationError("Resposta inválida.")
    reconciliar()
    with transaction.atomic():
        autor = Usuario.objects.select_for_update().get(pk=pessoa.pk)
        atual = Contraproposta.objects.select_for_update().get(pk=proposta.pk)
        pedido = atual.solicitacao
        if atual.status != "aguardando" or timezone.now() >= atual.prazo:
            raise ValidationError("Esta contraproposta já foi encerrada.")
        if resposta == "aceita":
            itens = list(atual.itens.values_list("laboratorio_id", "data", "hora_inicio"))
            salas = _travar_laboratorios({i[0] for i in itens})
            agora = timezone.localtime()
            if agora >= atual.prazo:
                raise ValidationError("O prazo para resposta terminou.")
            conferir_alteracao(pedido, autor, itens, agora, motivo=justificativa)
            confirmar_itens(pedido, salas, itens, agora)
        atual.status = resposta
        atual.respondida_em = timezone.now()
        atual.justificativa_resposta = justificativa.strip()
        atual.save(update_fields=["status", "respondida_em", "justificativa_resposta"])
        mensagem = f"Contraproposta #{atual.pk} {resposta}."
        registrar(pedido, "resposta", mensagem)
        avisar_coordenacao(pedido, "resposta", mensagem)
