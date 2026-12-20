from django.db import models


class Laboratorio(models.Model):
    nome = models.CharField(max_length=120)
    codigo = models.CharField("código", max_length=30, unique=True)
    capacidade = models.PositiveIntegerField()
    quantidade_computadores = models.PositiveIntegerField("computadores")
    localizacao = models.CharField("localização", max_length=180)
    descricao = models.TextField("descrição")
    recursos = models.TextField()
    ativo = models.BooleanField(default=True)
    ativado_em = models.DateTimeField(null=True, editable=False)
    desativado_em = models.DateTimeField(null=True, editable=False)

    class Meta:
        ordering = ["codigo"]

    def __str__(self):
        return f"{self.codigo} · {self.nome}"
