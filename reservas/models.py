from datetime import time

from django.db import models
from django.db.models import F, Q

from laboratorios.models import Laboratorio
from usuarios.models import Disciplina, Usuario


class Configuracao(models.Model):
    id = models.PositiveSmallIntegerField(primary_key=True, default=1, editable=False)
    max_blocos = models.PositiveSmallIntegerField("Máximo de blocos por avulsa", default=6)
    antecedencia_maxima_dias = models.PositiveSmallIntegerField("Antecedência máxima em dias", default=30)

    class Meta:
        constraints = [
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


class Solicitacao(models.Model):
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
    motivo_recusa = models.TextField(blank=True)
    motivo_cancelamento = models.TextField(blank=True)
    data_decisao = models.DateTimeField(null=True, blank=True)
    nome_laboratorio = models.CharField(max_length=160, blank=True)

    class Meta(Bloco.Meta):
        indexes = [models.Index(fields=["data", "laboratorio", "status"])]


class Bloqueio(models.Model):
    laboratorio = models.ForeignKey(Laboratorio, models.PROTECT)
    inicio = models.DateTimeField()
    fim = models.DateTimeField()
    justificativa = models.TextField()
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
