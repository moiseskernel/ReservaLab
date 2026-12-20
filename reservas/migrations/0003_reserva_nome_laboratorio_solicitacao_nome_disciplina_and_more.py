import django.db.models.deletion
from django.conf import settings
from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ('reservas', '0002_initial'),
        migrations.swappable_dependency(settings.AUTH_USER_MODEL),
    ]

    operations = [
        migrations.AddField(
            model_name='reserva',
            name='nome_laboratorio',
            field=models.CharField(blank=True, max_length=160),
        ),
        migrations.AddField(
            model_name='solicitacao',
            name='nome_disciplina',
            field=models.CharField(blank=True, max_length=120),
        ),
        migrations.AddField(
            model_name='solicitacao',
            name='nome_professor',
            field=models.CharField(blank=True, max_length=180),
        ),
        migrations.CreateModel(
            name='Configuracao',
            fields=[
                ('id', models.PositiveSmallIntegerField(default=1, editable=False, primary_key=True, serialize=False)),
                ('max_blocos', models.PositiveSmallIntegerField(default=6, verbose_name='Máximo de blocos por avulsa')),
                ('antecedencia_maxima_dias', models.PositiveSmallIntegerField(default=30, verbose_name='Antecedência máxima em dias')),
            ],
            options={
                'constraints': [models.CheckConstraint(condition=models.Q(('antecedencia_maxima_dias__gt', 0), ('id', 1), ('max_blocos__gt', 0)), name='configuracao_unica_positiva')],
            },
        ),
        migrations.CreateModel(
            name='EventoReserva',
            fields=[
                ('id', models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name='ID')),
                ('evento', models.CharField(max_length=40)),
                ('mensagem', models.TextField()),
                ('criado_em', models.DateTimeField(auto_now_add=True)),
                ('entregue_em', models.DateTimeField(db_index=True, null=True)),
                ('destinatario', models.ForeignKey(on_delete=django.db.models.deletion.PROTECT, to=settings.AUTH_USER_MODEL)),
                ('solicitacao', models.ForeignKey(on_delete=django.db.models.deletion.PROTECT, to='reservas.solicitacao')),
            ],
        ),
        migrations.CreateModel(
            name='PeriodoLetivo',
            fields=[
                ('id', models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name='ID')),
                ('nome', models.CharField(max_length=100)),
                ('inicio', models.DateField(verbose_name='Início')),
                ('fim', models.DateField()),
                ('ativo', models.BooleanField(default=True)),
            ],
            options={
                'ordering': ['-inicio', 'id'],
                'constraints': [models.CheckConstraint(condition=models.Q(('fim__gte', models.F('inicio'))), name='periodo_valido')],
            },
        ),
        migrations.CreateModel(
            name='DataIndisponivel',
            fields=[
                ('id', models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name='ID')),
                ('data', models.DateField()),
                ('descricao', models.CharField(max_length=150, verbose_name='Feriado ou recesso')),
                ('periodo', models.ForeignKey(on_delete=django.db.models.deletion.PROTECT, related_name='excecoes', to='reservas.periodoletivo')),
            ],
            options={
                'ordering': ['data'],
                'constraints': [models.UniqueConstraint(fields=('periodo', 'data'), name='excecao_unica')],
            },
        ),
    ]
