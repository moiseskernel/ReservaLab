import django.db.models.deletion
from django.db import migrations, models


class Migration(migrations.Migration):

    initial = True

    dependencies = [
        ('laboratorios', '0001_initial'),
    ]

    operations = [
        migrations.CreateModel(
            name='Solicitacao',
            fields=[
                ('id', models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name='ID')),
                ('turma', models.CharField(max_length=80)),
                ('descricao_atividade', models.TextField()),
                ('justificativa_dois_labs', models.TextField(blank=True)),
                ('data_solicitacao', models.DateTimeField(auto_now_add=True)),
            ],
        ),
        migrations.CreateModel(
            name='Bloqueio',
            fields=[
                ('id', models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name='ID')),
                ('inicio', models.DateTimeField()),
                ('fim', models.DateTimeField()),
                ('justificativa', models.TextField()),
                ('ativo', models.BooleanField(default=True)),
                ('laboratorio', models.ForeignKey(on_delete=django.db.models.deletion.PROTECT, to='laboratorios.laboratorio')),
            ],
        ),
        migrations.CreateModel(
            name='Reserva',
            fields=[
                ('id', models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name='ID')),
                ('data', models.DateField()),
                ('hora_inicio', models.TimeField()),
                ('status', models.CharField(choices=[('pendente', 'Pendente'), ('aprovado', 'Aprovado'), ('recusado', 'Recusado'), ('cancelado', 'Cancelado'), ('expirado', 'Expirado'), ('concluido', 'Concluído')], default='pendente', max_length=10)),
                ('motivo_recusa', models.TextField(blank=True)),
                ('motivo_cancelamento', models.TextField(blank=True)),
                ('data_decisao', models.DateTimeField(blank=True, null=True)),
                ('laboratorio', models.ForeignKey(on_delete=django.db.models.deletion.PROTECT, to='laboratorios.laboratorio')),
            ],
            options={
                'abstract': False,
            },
        ),
        migrations.CreateModel(
            name='Ocupacao',
            fields=[
                ('id', models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name='ID')),
                ('data', models.DateField()),
                ('hora_inicio', models.TimeField()),
                ('bloqueio', models.ForeignKey(blank=True, null=True, on_delete=django.db.models.deletion.PROTECT, to='reservas.bloqueio')),
                ('laboratorio', models.ForeignKey(on_delete=django.db.models.deletion.PROTECT, to='laboratorios.laboratorio')),
                ('reserva', models.OneToOneField(blank=True, null=True, on_delete=django.db.models.deletion.PROTECT, to='reservas.reserva')),
            ],
            options={
                'abstract': False,
            },
        ),
    ]
