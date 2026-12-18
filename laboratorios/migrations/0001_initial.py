from django.db import migrations, models


class Migration(migrations.Migration):

    initial = True

    dependencies = [
    ]

    operations = [
        migrations.CreateModel(
            name='Laboratorio',
            fields=[
                ('id', models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name='ID')),
                ('nome', models.CharField(max_length=120)),
                ('codigo', models.CharField(max_length=30, unique=True, verbose_name='código')),
                ('capacidade', models.PositiveIntegerField()),
                ('quantidade_computadores', models.PositiveIntegerField(verbose_name='computadores')),
                ('localizacao', models.CharField(max_length=180, verbose_name='localização')),
                ('descricao', models.TextField(verbose_name='descrição')),
                ('recursos', models.TextField()),
                ('ativo', models.BooleanField(default=True)),
            ],
            options={
                'ordering': ['codigo'],
            },
        ),
    ]
