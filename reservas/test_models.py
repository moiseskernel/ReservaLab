from concurrent.futures import ThreadPoolExecutor
from datetime import date, time
from threading import Barrier

from django.core.management import call_command
from django.db import IntegrityError, connections, transaction
from django.test import TestCase, TransactionTestCase, override_settings

from usuarios.models import Usuario
from .models import Ocupacao, Reserva


@override_settings(DEMONSTRACAO=True)
class Integridade(TestCase):
    def setUp(self):
        call_command("demonstracao")

    def test_seed_idempotente(self):
        call_command("demonstracao")
        self.assertEqual(Usuario.objects.get(username="coord.demo", perfil="coordenador").nome_completo, "Mike")
        self.assertEqual(Usuario.objects.get(username="prof.demo", perfil="professor").nome_completo, "José Neto")
        self.assertEqual(Ocupacao.objects.count(), 16)
        self.assertFalse(Usuario.objects.first().has_usable_password())

    def test_coordenador_unico(self):
        with self.assertRaises(IntegrityError), transaction.atomic():
            Usuario.objects.create_user("outro", email="outro@campus.example",
                                        status="ativa", perfil="coordenador")

    def test_horario_e_origem(self):
        bloco = Reserva.objects.first()
        for data, hora in [(date(2026, 12, 20), time(7)), (bloco.data, time(6)),
                           (bloco.data, time(7, 30)), (bloco.data, time(22))]:
            with self.assertRaises(IntegrityError), transaction.atomic():
                Reserva.objects.filter(pk=bloco.pk).update(data=data, hora_inicio=hora)
        with self.assertRaises(IntegrityError), transaction.atomic():
            Ocupacao.objects.filter(reserva=bloco).update(reserva=None)


@override_settings(DEMONSTRACAO=True)
class Concorrencia(TransactionTestCase):
    def test_dois_escritores_disputam_mesmo_bloco(self):
        call_command("demonstracao")
        exemplo = Reserva.objects.first()
        chave = dict(laboratorio_id=exemplo.laboratorio_id, data=exemplo.data, hora_inicio=time(12))
        barreira = Barrier(2)

        def tentar():
            try:
                with transaction.atomic():
                    reserva = Reserva.objects.create(**chave, solicitacao_id=exemplo.solicitacao_id)
                    barreira.wait(timeout=10)
                    Ocupacao.objects.create(**chave, reserva=reserva)
                return True
            except IntegrityError as erro:
                if erro.args[0] != 1062:
                    raise
                return False
            finally:
                connections.close_all()

        with ThreadPoolExecutor(max_workers=2) as grupo:
            resultados = list(grupo.map(lambda _: tentar(), range(2)))
        self.assertCountEqual(resultados, [True, False])
        self.assertEqual(Reserva.objects.filter(**chave).count(), 1)
        self.assertEqual(Ocupacao.objects.filter(**chave).count(), 1)
