from django.db import migrations


def preservar(apps, schema_editor):
    banco = schema_editor.connection.alias
    apps.get_model("reservas", "Configuracao").objects.using(banco).get_or_create(pk=1)
    pedidos = apps.get_model("reservas", "Solicitacao").objects.using(banco)
    blocos = apps.get_model("reservas", "Reserva").objects.using(banco)
    for pedido in pedidos.select_related("usuario", "disciplina").iterator():
        pedidos.filter(pk=pedido.pk, nome_professor="", nome_disciplina="").update(
            nome_professor=pedido.usuario.nome_completo, nome_disciplina=pedido.disciplina.nome,
        )
    for bloco in blocos.select_related("laboratorio").iterator():
        lab = bloco.laboratorio
        blocos.filter(pk=bloco.pk, nome_laboratorio="").update(
            nome_laboratorio=f"{lab.codigo} · {lab.nome}",
        )


class Migration(migrations.Migration):

    dependencies = [
        ('reservas', '0003_reserva_nome_laboratorio_solicitacao_nome_disciplina_and_more'),
    ]

    operations = [
        migrations.RunPython(preservar, migrations.RunPython.noop),
    ]
