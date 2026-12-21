from django.contrib.auth.models import AbstractUser
from django.db import models
from django.db.models import Q


class Usuario(AbstractUser):
    class Perfil(models.TextChoices):
        PROFESSOR = "professor", "Professor"
        COORDENADOR = "coordenador", "Coordenador"

    class Status(models.TextChoices):
        PENDENTE = "pendente", "Pendente"
        ATIVA = "ativa", "Ativa"
        RECUSADA = "recusada", "Recusada"
        DESATIVADA = "desativada", "Desativada"

    first_name = last_name = None
    nome_completo = models.CharField("nome completo", max_length=180)
    email = models.EmailField("e-mail institucional", unique=True)
    perfil = models.CharField(max_length=12, choices=Perfil, default=Perfil.PROFESSOR)
    status = models.CharField(max_length=12, choices=Status, default=Status.PENDENTE)
    motivo_recusa = models.TextField(blank=True)
    data_decisao = models.DateTimeField(null=True, blank=True)
    desativado_em = models.DateTimeField(null=True, blank=True)
    motivo_desativacao = models.TextField(blank=True)
    tema = models.CharField(max_length=6, default="claro", choices=[("claro", "Claro"), ("escuro", "Escuro")])
    REQUIRED_FIELDS = ["email", "nome_completo"]

    # O MySQL permite vários NULL em índice único. Somente a coordenação ativa gera 1.
    coordenacao_ativa = models.GeneratedField(
        expression=models.Case(
            models.When(perfil="coordenador", status="ativa", then=models.Value(1)),
            default=models.Value(None),
        ), output_field=models.IntegerField(), db_persist=True, unique=True, null=True,
    )

    @property
    def is_active(self):
        return self.status == self.Status.ATIVA

    @property
    def coordenador(self):
        return self.is_active and self.perfil == self.Perfil.COORDENADOR

    @property
    def iniciais(self):
        partes = self.nome_completo.split()
        return "".join(p[0] for p in partes[:1] + partes[1:][-1:]).upper()

    @property
    def disciplinas_validas(self):
        return Disciplina.objects.filter(ativo=True, vinculos__usuario=self,
                                         vinculos__status=Vinculo.Status.APROVADO)

    def get_full_name(self):
        return self.nome_completo

    def get_short_name(self):
        return self.nome_completo.partition(" ")[0]

    class Meta:
        constraints = [
            models.CheckConstraint(condition=~Q(status="recusada") | ~Q(motivo_recusa=""),
                                   name="recusa_com_motivo"),
            models.CheckConstraint(condition=Q(perfil__in=["professor", "coordenador"]),
                                   name="perfil_conhecido"),
        ]


class Disciplina(models.Model):
    nome = models.CharField(max_length=120)
    codigo = models.CharField("código", max_length=30, unique=True)
    ativo = models.BooleanField(default=True)

    class Meta:
        ordering = ["nome", "codigo"]

    def __str__(self):
        return f"{self.nome} ({self.codigo})"


class Vinculo(models.Model):
    class Status(models.TextChoices):
        PENDENTE = "pendente", "Pendente"
        APROVADO = "aprovado", "Aprovado"
        RECUSADO = "recusado", "Recusado"
        RETIRADO = "retirado", "Retirado"

    usuario = models.ForeignKey(Usuario, models.PROTECT, related_name="vinculos")
    disciplina = models.ForeignKey(Disciplina, models.PROTECT, related_name="vinculos")
    status = models.CharField(max_length=10, choices=Status, default=Status.PENDENTE)
    data_pedido = models.DateTimeField(auto_now_add=True)
    data_decisao = models.DateTimeField(null=True, blank=True)
    retirado_em = models.DateTimeField(null=True, blank=True)

    class Meta:
        constraints = [
            models.UniqueConstraint(fields=["usuario", "disciplina"], name="vinculo_unico")
        ]


class PedidoDisciplina(models.Model):
    class Tipo(models.TextChoices):
        INCLUSAO = "inclusao", "Inclusão"
        RETIRADA = "retirada", "Retirada"

    class Status(models.TextChoices):
        PENDENTE = "pendente", "Pendente"
        APROVADO = "aprovado", "Aprovado"
        RECUSADO = "recusado", "Recusado"

    professor = models.ForeignKey(Usuario, models.PROTECT, related_name="pedidos_disciplinas")
    disciplina = models.ForeignKey(Disciplina, models.PROTECT, related_name="pedidos")
    tipo = models.CharField(max_length=10, choices=Tipo)
    status = models.CharField(max_length=10, choices=Status, default=Status.PENDENTE)
    solicitado_em = models.DateTimeField(auto_now_add=True)
    decidido_em = models.DateTimeField(null=True, blank=True)
    decidido_por = models.ForeignKey(
        Usuario, models.PROTECT, null=True, blank=True, related_name="decisoes_disciplinas",
    )
    motivo = models.TextField(blank=True)

    class Meta:
        ordering = ["-solicitado_em", "-pk"]
        indexes = [models.Index(fields=["status", "tipo", "-solicitado_em"])]


class PedidoRecuperacaoSenha(models.Model):
    class Status(models.TextChoices):
        PENDENTE = "pendente", "Pendente"
        AUTORIZADO = "autorizado", "Autorizado"
        USADO = "usado", "Usado"
        RECUSADO = "recusado", "Recusado"
        EXPIRADO = "expirado", "Expirado"

    professor = models.ForeignKey(Usuario, models.PROTECT, related_name="pedidos_recuperacao")
    status = models.CharField(max_length=12, choices=Status, default=Status.PENDENTE)
    solicitado_em = models.DateTimeField(auto_now_add=True)
    autorizado_em = models.DateTimeField(null=True, blank=True)
    autorizado_por = models.ForeignKey(
        Usuario, models.PROTECT, null=True, blank=True, related_name="recuperacoes_autorizadas",
    )
    expira_em = models.DateTimeField(null=True, blank=True)
    token_hash = models.CharField(max_length=64, blank=True)
    consumido_em = models.DateTimeField(null=True, blank=True)

    class Meta:
        ordering = ["-solicitado_em", "-pk"]
        indexes = [models.Index(fields=["status", "-solicitado_em"])]
