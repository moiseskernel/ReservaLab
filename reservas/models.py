from datetime import time

from django.db import models
from django.db.models import F, Q

from laboratorios.models import Laboratorio
from usuarios.models import Disciplina, Usuario


class Solicitacao(models.Model):
    usuario = models.ForeignKey(Usuario, models.PROTECT)
    disciplina = models.ForeignKey(Disciplina, models.PROTECT)
    turma = models.CharField(max_length=80)
    descricao_atividade = models.TextField()
    justificativa_dois_labs = models.TextField(blank=True)
    data_solicitacao = models.DateTimeField(auto_now_add=True)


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
