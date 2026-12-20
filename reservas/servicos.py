from collections import Counter, defaultdict
from datetime import datetime, time

from django.core.exceptions import PermissionDenied, ValidationError
from django.db import IntegrityError, transaction
from django.utils import timezone

from laboratorios.models import Laboratorio
from usuarios.models import Usuario, Vinculo
from .eventos import registrar
from .models import Configuracao, DataIndisponivel, Ocupacao, PeriodoLetivo, Reserva, Solicitacao
from .prazos import dentro_do_prazo, reconciliar


def limites():
    return Configuracao.objects.get_or_create(pk=1)[0]


def impedimento(dia, hoje, configuracao=None):
    if dia < hoje:
        return "Data passada"
    if dia.weekday() == 6:
        return "Domingo"
    if configuracao and (dia - hoje).days > configuracao.antecedencia_maxima_dias:
        return "Excede a antecedência máxima"
    periodos = PeriodoLetivo.objects.filter(ativo=True, inicio__lte=dia, fim__gte=dia)
    if not periodos.exists():
        return "Fora do período letivo"
    excecao = DataIndisponivel.objects.filter(periodo__in=periodos, data=dia).first()
    return excecao.descricao if excecao else ""


def _travar_laboratorios(ids):
    labs = Laboratorio.objects.select_for_update().filter(pk__in=ids, ativo=True).order_by("pk")
    resultado = {lab.pk: lab for lab in labs}
    if set(resultado) != set(ids):
        raise ValidationError("Um laboratório foi desativado ou não existe.")
    return resultado


def validar_horarios(pessoa, itens, agora, periodo=None, ignorar=()):
    """Valida a seleção e informa se a atividade precisa de justificativa."""
    configuracao = limites()
    if periodo:
        if not periodo.ativo or not itens or any(not periodo.inicio <= dia <= periodo.fim for _, dia, _ in itens):
            raise ValidationError("A programação precisa estar dentro do período letivo ativo.")
        por_dia = Counter(dia for _, dia, _ in itens)
        if max(por_dia.values()) > configuracao.max_periodicos:
            raise ValidationError(f"Escolha até {configuracao.max_periodicos} blocos por dia na programação.")
    elif not itens or len(itens) > configuracao.max_blocos:
        raise ValidationError(f"Escolha de 1 a {configuracao.max_blocos} blocos por solicitação.")
    if len(set(itens)) != len(itens):
        raise ValidationError("Há um horário repetido para o mesmo laboratório.")
    datas = {dia for _, dia, _ in itens}
    excecoes = dict(DataIndisponivel.objects.filter(
        periodo__ativo=True, data__in=datas,
    ).values_list("data", "descricao"))
    for dia in datas:
        motivo = excecoes.get(dia) if periodo else impedimento(dia, agora.date(), configuracao)
        if dia.weekday() == 6:
            motivo = "Domingo"
        if motivo:
            raise ValidationError(f"{dia:%d/%m/%Y} · {motivo}.")
    simultaneos = defaultdict(set)
    ocupados = set()
    ocupacoes = Ocupacao.objects.filter(data__in=datas, hora_inicio__in={hora for _, _, hora in itens})
    if ignorar:
        ocupacoes = ocupacoes.exclude(reserva_id__in=ignorar)
    for lab, dia, hora, dono in ocupacoes.values_list(
            "laboratorio_id", "data", "hora_inicio", "reserva__solicitacao__usuario_id"):
        ocupados.add((lab, dia, hora))
        if dono == pessoa.pk:
            simultaneos[dia, hora].add(lab)

    exige_justificativa = False
    for lab, dia, hora in itens:
        if hora not in [time(h) for h in range(7, 22)]:
            raise ValidationError("Escolha horas inteiras entre 07h e 21h.")
        if timezone.make_aware(datetime.combine(dia, hora)) < agora:
            raise ValidationError("O horário escolhido já passou.")
        if (lab, dia, hora) in ocupados:
            raise ValidationError(f"Horário indisponível em {dia:%d/%m} às {hora:%H:%M}. Revise a seleção.")
        salas = simultaneos[dia, hora]
        salas.add(lab)
        if len(salas) > 2:
            raise ValidationError("O limite é de dois laboratórios simultâneos por professor.")
        if len(salas) == 2:
            exige_justificativa = True
    return exige_justificativa


def solicitar(pessoa, itens, disciplina, turma, descricao_atividade, justificativa_dois_labs="", *, programacao=None):
    reconciliar()
    try:
        with transaction.atomic():
            # A linha do professor também protege pedidos paralelos em laboratórios distintos.
            autor = Usuario.objects.select_for_update().get(pk=pessoa.pk)
            if not autor.is_active:
                raise PermissionDenied
            labs = _travar_laboratorios({item[0] for item in itens})
            vinculo = Vinculo.objects.select_for_update().select_related("disciplina").filter(
                usuario=autor, disciplina=disciplina, disciplina__ativo=True, status="aprovado",
            ).first()
            if not vinculo:
                raise ValidationError("Selecione uma disciplina aprovada para sua conta.")
            if not turma.strip() or not descricao_atividade.strip():
                raise ValidationError("Informe a turma e a atividade.")
            agora = timezone.localtime()
            periodo = programacao.periodo if programacao else None
            if validar_horarios(autor, itens, agora, periodo) and not justificativa_dois_labs.strip():
                raise ValidationError("Justifique o uso de dois laboratórios no mesmo horário.")
            pedido = Solicitacao.objects.create(
                programacao=programacao, usuario=autor, disciplina=vinculo.disciplina, nome_professor=autor.nome_completo,
                nome_disciplina=vinculo.disciplina.nome, turma=turma.strip(),
                descricao_atividade=descricao_atividade.strip(),
                justificativa_dois_labs=justificativa_dois_labs.strip(),
            )
            for codigo, dia, hora in sorted(itens):
                dados = dict(laboratorio=labs[codigo], data=dia, hora_inicio=hora)
                reserva = Reserva.objects.create(
                    **dados, solicitacao=pedido, nome_laboratorio=str(labs[codigo]),
                    status="aprovado" if autor.coordenador else "pendente",
                    data_decisao=agora if autor.coordenador else None,
                )
                Ocupacao.objects.create(**dados, reserva=reserva)
            if autor.coordenador:
                registrar(pedido, "aprovacao", "Sua reserva foi aprovada automaticamente.")
            else:
                coordenador = Usuario.objects.filter(coordenacao_ativa=1).first()
                if not coordenador:
                    raise ValidationError("A coordenação está indisponível para receber solicitações.")
                registrar(pedido, "solicitacao", f"{autor.nome_completo} solicitou {len(itens)} bloco(s).",
                          destinatario=coordenador)
            return pedido
    except IntegrityError as erro:
        if erro.args[0] != 1062:
            raise
        raise ValidationError("Horário indisponível. Atualize a agenda e tente novamente.") from erro


def decidir(gestor, decisoes):
    if not gestor.coordenador:
        raise PermissionDenied
    if not decisoes:
        raise ValidationError("Escolha pelo menos um bloco para decidir.")
    reconciliar()
    with transaction.atomic():
        consulta = Reserva.objects.filter(pk__in=decisoes)
        # A mesma ordem dos pedidos evita travas cruzadas ao registrar os eventos.
        autores = set(consulta.values_list("solicitacao__usuario_id", flat=True))
        pessoas = Usuario.objects.select_for_update().filter(pk__in=autores).order_by("pk")
        ativos = {p.pk for p in pessoas if p.is_active}
        if not Usuario.objects.filter(pk=gestor.pk, coordenacao_ativa=1).exists():
            raise PermissionDenied
        labs = _travar_laboratorios(set(consulta.values_list("laboratorio_id", flat=True)))
        blocos = list(consulta.select_for_update().order_by("pk"))
        if len(blocos) != len(decisoes):
            raise ValidationError("Seleção inválida. Atualize a lista.")
        agora = timezone.localtime()
        resumos = defaultdict(list)
        for bloco in blocos:
            estado, motivo = decisoes[bloco.pk]
            if estado not in ("aprovado", "recusado"):
                raise ValidationError("Decisão inválida.")
            if bloco.status != "pendente" or not dentro_do_prazo(bloco, agora):
                raise ValidationError("Um dos blocos já foi analisado ou expirou. Confira a lista.")
            ocupacao = Ocupacao.objects.select_for_update().filter(
                reserva=bloco, laboratorio_id=bloco.laboratorio_id, data=bloco.data,
                hora_inicio=bloco.hora_inicio,
            ).first()
            if not ocupacao:
                raise ValidationError("A ocupação mudou. Atualize a lista.")
            if estado == "recusado":
                if not motivo.strip():
                    raise ValidationError("Informe o motivo de cada recusa ou um motivo comum.")
                bloco.motivo_recusa = motivo.strip()
                ocupacao.delete()
            else:
                pedido = bloco.solicitacao
                if pedido.usuario_id not in ativos or not pedido.usuario.disciplinas_validas.filter(
                        pk=pedido.disciplina_id).exists():
                    raise ValidationError("Confira a conta e a disciplina do professor.")
                # A antecedência máxima vale quando o pedido é enviado.
                if impedimento(bloco.data, agora.date()):
                    raise ValidationError("A data está indisponível no calendário letivo.")
            bloco.status = estado
            bloco.data_decisao = agora
            bloco.save(update_fields=["status", "data_decisao", "motivo_recusa"])
            texto = f"{labs[bloco.laboratorio_id].codigo} · {bloco.data:%d/%m} {bloco.hora_inicio:%H:%M} {estado}"
            resumos[bloco.solicitacao].append(f"{texto} {bloco.motivo_recusa}".strip())
        for pedido, resumo in resumos.items():
            registrar(pedido, "decisao", " | ".join(resumo))
