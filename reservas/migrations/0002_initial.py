import datetime
import django.db.models.deletion
from django.conf import settings
from django.db import migrations, models


class Migration(migrations.Migration):

    initial = True

    dependencies = [
        ('reservas', '0001_initial'),
        ('usuarios', '0001_initial'),
        migrations.swappable_dependency(settings.AUTH_USER_MODEL),
    ]

    operations = [
        migrations.AddField(
            model_name='solicitacao',
            name='disciplina',
            field=models.ForeignKey(on_delete=django.db.models.deletion.PROTECT, to='usuarios.disciplina'),
        ),
        migrations.AddField(
            model_name='solicitacao',
            name='usuario',
            field=models.ForeignKey(on_delete=django.db.models.deletion.PROTECT, to=settings.AUTH_USER_MODEL),
        ),
        migrations.AddField(
            model_name='reserva',
            name='solicitacao',
            field=models.ForeignKey(on_delete=django.db.models.deletion.PROTECT, related_name='reservas', to='reservas.solicitacao'),
        ),
        migrations.AddConstraint(
            model_name='bloqueio',
            constraint=models.CheckConstraint(condition=models.Q(('fim__gt', models.F('inicio')), models.Q(('justificativa', ''), _negated=True)), name='bloqueio_valido'),
        ),
        migrations.AddConstraint(
            model_name='ocupacao',
            constraint=models.CheckConstraint(condition=models.Q(models.Q(('data__week_day', 1), _negated=True), ('hora_inicio__in', [datetime.time(7, 0), datetime.time(8, 0), datetime.time(9, 0), datetime.time(10, 0), datetime.time(11, 0), datetime.time(12, 0), datetime.time(13, 0), datetime.time(14, 0), datetime.time(15, 0), datetime.time(16, 0), datetime.time(17, 0), datetime.time(18, 0), datetime.time(19, 0), datetime.time(20, 0), datetime.time(21, 0)])), name='ocupacao_horario_valido'),
        ),
        migrations.AddConstraint(
            model_name='ocupacao',
            constraint=models.UniqueConstraint(fields=('laboratorio', 'data', 'hora_inicio'), name='ocupacao_unica'),
        ),
        migrations.AddConstraint(
            model_name='ocupacao',
            constraint=models.CheckConstraint(condition=models.Q(models.Q(('bloqueio__isnull', False), ('reserva__isnull', True)), models.Q(('bloqueio__isnull', True), ('reserva__isnull', False)), _connector='OR'), name='origem_exclusiva'),
        ),
        migrations.AddIndex(
            model_name='reserva',
            index=models.Index(fields=['data', 'laboratorio', 'status'], name='reservas_re_data_37d07c_idx'),
        ),
        migrations.AddConstraint(
            model_name='reserva',
            constraint=models.CheckConstraint(condition=models.Q(models.Q(('data__week_day', 1), _negated=True), ('hora_inicio__in', [datetime.time(7, 0), datetime.time(8, 0), datetime.time(9, 0), datetime.time(10, 0), datetime.time(11, 0), datetime.time(12, 0), datetime.time(13, 0), datetime.time(14, 0), datetime.time(15, 0), datetime.time(16, 0), datetime.time(17, 0), datetime.time(18, 0), datetime.time(19, 0), datetime.time(20, 0), datetime.time(21, 0)])), name='reserva_horario_valido'),
        ),
    ]
