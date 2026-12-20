from datetime import time

from django.db import models
from django.db.models import F, Q

from laboratorios.models import Laboratorio
from usuarios.models import Disciplina, Usuario


class Configuracao(models.Model):
    id = models.PositiveSmallIntegerField(primary_key=True, default=1, editable=False)
    max_blocos = models.PositiveSmallIntegerField("Máximo de blocos por avulsa", default=6)
    max_periodicos = models.PositiveSmallIntegerField("Máximo de blocos por dia de uma periódica", default=6)
    antecedencia_maxima_dias = models.PositiveSmallIntegerField("Antecedência máxima em dias", default=30)

    class Meta:
        constraints = [
            models.CheckConstraint(condition=Q(max_periodicos__gt=0), name="limite_periodico_positivo"),
            models.CheckConstraint(
                condition=Q(id=1, max_blocos__gt=0, antecedencia_maxima_dias__gt=0),
                name="configuracao_unica_positiva",
            ),
        ]


class PeriodoLetivo(models.Model):
    nome = models.CharField(max_length=100)
    inicio = models.DateField("Início")
    fim = models.DateField()
    ativo = models.BooleanField(default=True)

    class Meta:
        constraints = [
            models.CheckConstraint(condition=Q(fim__gte=F("inicio")), name="periodo_valido"),
        ]
        ordering = ["-inicio", "id"]

    def __str__(self):
        return f"{self.nome} · {self.inicio:%d/%m/%Y} a {self.fim:%d/%m/%Y}"


class DataIndisponivel(models.Model):
    periodo = models.ForeignKey(PeriodoLetivo, models.PROTECT, related_name="excecoes")
    data = models.DateField()
    descricao = models.CharField("Feriado ou recesso", max_length=150)

    class Meta:
        constraints = [
            models.UniqueConstraint(fields=["periodo", "data"], name="excecao_unica"),
        ]
        ordering = ["data"]


class Programacao(models.Model):
    periodo = models.ForeignKey(PeriodoLetivo, models.PROTECT)
    inicio = models.DateField()
    fim = models.DateField()

    class Meta:
        constraints = [models.CheckConstraint(condition=Q(fim__gte=F("inicio")), name="programacao_valida")]


class PadraoSemanal(models.Model):
    programacao = models.ForeignKey(Programacao, models.PROTECT, related_name="padroes")
    laboratorio = models.ForeignKey(Laboratorio, models.PROTECT)
    dia_semana = models.PositiveSmallIntegerField()
    hora_inicio = models.TimeField()

    class Meta:
        constraints = [
            models.UniqueConstraint(fields=["programacao", "laboratorio", "dia_semana", "hora_inicio"],
                                    name="padrao_unico"),
            models.CheckConstraint(condition=Q(dia_semana__lte=5, hora_inicio__in=[time(h) for h in range(7, 22)]),
                                   name="padrao_valido"),
        ]


class Solicitacao(models.Model):
    programacao = models.ForeignKey(Programacao, models.PROTECT, null=True, blank=True)
    usuario = models.ForeignKey(Usuario, models.PROTECT)
    disciplina = models.ForeignKey(Disciplina, models.PROTECT)
    turma = models.CharField(max_length=80)
    descricao_atividade = models.TextField()
    justificativa_dois_labs = models.TextField(blank=True)
    data_solicitacao = models.DateTimeField(auto_now_add=True)
    nome_professor = models.CharField(max_length=180, blank=True)
    nome_disciplina = models.CharField(max_length=120, blank=True)

    @property
    def estado(self):
        if self.programacao_id and self.propostas.filter(status="aguardando").exists():
            return "Aguardando contraproposta"
        estados = {bloco.status for bloco in self.reservas.all()}
        if len(estados) == 1:
            return Reserva.Status(estados.pop()).label
        if "pendente" in estados:
            return "Em análise"
        if estados & {"aprovado", "concluido"}:
            return "Parcialmente aprovado" if estados - {"aprovado", "concluido"} else "Aprovado"
        return "Encerrado"


class Bloco(models.Model):
    laboratorio = models.ForeignKey(Laboratorio, models.PROTECT)
    data = models.DateField()
    hora_inicio = models.TimeField()

    @property
    def hora_fim(self):
        return time(self.hora_inicio.hour + 1)

    class Meta:
        abstract = True
        constraints = [
            models.CheckConstraint(
                condition=~Q(data__week_day=1) & Q(hora_inicio__in=[time(h) for h in range(7, 22)]),
                name="%(class)s_horario_valido",
            )
        ]


class Reserva(Bloco):
    class Status(models.TextChoices):
        PENDENTE = "pendente", "Pendente"
        APROVADO = "aprovado", "Aprovado"
        RECUSADO = "recusado", "Recusado"
        CANCELADO = "cancelado", "Cancelado"
        EXPIRADO = "expirado", "Expirado"
        CONCLUIDO = "concluido", "Concluído"

    solicitacao = models.ForeignKey(Solicitacao, models.PROTECT, related_name="reservas")
    status = models.CharField(choices=Status, max_length=10, default=Status.PENDENTE)
    anterior = models.OneToOneField("self", models.PROTECT, null=True, blank=True, related_name="substituta")
    cancelada_em = models.DateTimeField(null=True, blank=True)
    motivo_recusa = models.TextField(blank=True)
    motivo_cancelamento = models.TextField(blank=True)
    data_decisao = models.DateTimeField(null=True, blank=True)
    nome_laboratorio = models.CharField(max_length=160, blank=True)

    def __str__(self):
        return f"{self.nome_laboratorio} · {self.data:%d/%m/%Y} · {self.hora_inicio:%H:%M} – {self.hora_fim:%H:%M}"

    class Meta(Bloco.Meta):
        indexes = [models.Index(fields=["data", "laboratorio", "status"])]


class Bloqueio(models.Model):
    laboratorio = models.ForeignKey(Laboratorio, models.PROTECT)
    inicio = models.DateTimeField()
    fim = models.DateTimeField()
    justificativa = models.TextField()
    motivo_desbloqueio = models.TextField(blank=True)
    liberado_em = models.DateTimeField(null=True, blank=True)
    ativo = models.BooleanField(default=True)

    class Meta:
        constraints = [
            models.CheckConstraint(condition=Q(fim__gt=F("inicio")) & ~Q(justificativa=""),
                                   name="bloqueio_valido")
        ]


class Ocupacao(Bloco):
    reserva = models.OneToOneField(Reserva, models.PROTECT, null=True, blank=True)
    bloqueio = models.ForeignKey(Bloqueio, models.PROTECT, null=True, blank=True)

    class Meta(Bloco.Meta):
        constraints = Bloco.Meta.constraints + [
            models.UniqueConstraint(fields=["laboratorio", "data", "hora_inicio"],
                                    name="ocupacao_unica"),
            models.CheckConstraint(
                condition=(Q(reserva__isnull=True, bloqueio__isnull=False)
                           | Q(reserva__isnull=False, bloqueio__isnull=True)),
                name="origem_exclusiva",
            ),
        ]


class EventoReserva(models.Model):
    """Eventos do domínio aguardando entrega ao serviço de notificações."""
    solicitacao = models.ForeignKey(Solicitacao, models.PROTECT)
    destinatario = models.ForeignKey(Usuario, models.PROTECT)
    evento = models.CharField(max_length=40)
    mensagem = models.TextField()
    criado_em = models.DateTimeField(auto_now_add=True)
    entregue_em = models.DateTimeField(null=True, db_index=True)

class Contraproposta(models.Model):
    solicitacao = models.ForeignKey(Solicitacao, models.PROTECT, related_name="propostas")
    substituidos = models.ManyToManyField(Reserva, related_name="ofertas")
    justificativa = models.TextField()
    criada_em = models.DateTimeField(auto_now_add=True)
    prazo = models.DateTimeField(db_index=True)
    justificativa_resposta = models.TextField(blank=True)
    respondida_em = models.DateTimeField(null=True, blank=True)
    status = models.CharField(default="aguardando", max_length=12, choices=[
        ("aguardando", "Aguardando"), ("aceita", "Aceita"), ("recusada", "Recusada"),
        ("expirada", "Expirada"), ("cancelada", "Cancelada"),
    ])


class ItemProposta(Bloco):
    proposta = models.ForeignKey(Contraproposta, models.PROTECT, related_name="itens")
    nome_laboratorio = models.CharField(max_length=160)

    class Meta(Bloco.Meta):
        ordering = ["data", "hora_inicio", "laboratorio_id"]
        constraints = Bloco.Meta.constraints + [
            models.UniqueConstraint(fields=["proposta", "laboratorio", "data", "hora_inicio"],
                                    name="oferta_unica"),
        ]

    def __str__(self):
        return f"{self.nome_laboratorio} · {self.data:%d/%m/%Y} · {self.hora_inicio:%H:%M} – {self.hora_fim:%H:%M}"
