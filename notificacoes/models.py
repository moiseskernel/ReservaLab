from django.conf import settings
from django.db import models


class Notificacao(models.Model):
    destinatario = models.ForeignKey(
        settings.AUTH_USER_MODEL, models.PROTECT, related_name="notificacoes",
    )
    evento = models.CharField(max_length=40)
    titulo = models.CharField(max_length=180)
    mensagem = models.TextField()
    referencia = models.CharField(max_length=80, blank=True)
    chave_ocorrencia = models.CharField(max_length=120)
    criada_em = models.DateTimeField(auto_now_add=True)
    lida_em = models.DateTimeField(null=True, blank=True)

    class Meta:
        ordering = ["-criada_em", "-pk"]
        constraints = [
            models.UniqueConstraint(
                fields=["destinatario", "chave_ocorrencia"],
                name="notificacao_destinatario_ocorrencia_unica",
            ),
        ]
        indexes = [models.Index(fields=["destinatario", "lida_em", "-criada_em"]) ]

    def __str__(self):
        return f"{self.titulo} · {self.destinatario_id}"

    @property
    def lida(self):
        return self.lida_em is not None
