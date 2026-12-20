from datetime import datetime, time, timedelta
from unittest.mock import Mock, patch

from django.core.exceptions import PermissionDenied
from django.test import TestCase, override_settings
from django.utils import timezone

from .consultas import consultar, disponibilidade_agora, periodo_atual, urgentes, utilizacao
from .eventos import entregar_pendentes
from .models import DataIndisponivel, EventoReserva, Reserva
from .test_avulsas import Cenario


@override_settings(DEMONSTRACAO=True)
class Consultas(Cenario, TestCase):
    def test_capacidade(self):
        dia = Reserva.objects.order_by("data").first().data
        resultado = utilizacao(self.coord, dia, dia)
        self.assertEqual(resultado, {"capacidade": 44, "ocupados": 2, "percentual": 4.55})
        self.assertEqual(utilizacao(self.coord, dia, dia, self.labs[0])["capacidade"], 14)
        DataIndisponivel.objects.create(periodo=periodo_atual(), data=dia, descricao="Recesso")
        self.assertIsNone(utilizacao(self.coord, dia, dia)["percentual"])

    def test_escopo(self):
        with self.assertRaises(PermissionDenied):
            consultar(self.prof, geral=True)
        self.assertFalse(consultar(self.prof, professor=self.outro).exists())
        self.assertEqual(consultar(self.coord, geral=True, professor=self.prof).count(), 4)
        self.assertFalse(consultar(self.coord).exists())

    def test_urgencia(self):
        self.pedir(self.item())
        instante = timezone.make_aware(datetime.combine(self.dia, time(8)))
        with patch("django.utils.timezone.now", return_value=instante - timedelta(hours=1)):
            self.assertEqual(len(urgentes(self.coord)), 1)
        with patch("django.utils.timezone.now", return_value=instante):
            self.assertEqual(disponibilidade_agora(self.coord)[self.labs[0].pk], "pendente")
        with patch("django.utils.timezone.now", return_value=instante + timedelta(minutes=21)):
            self.assertFalse(urgentes(self.coord))
            self.assertEqual(disponibilidade_agora(self.coord)[self.labs[0].pk], "livre")

    def test_contrato_de_entrega(self):
        pedido = self.pedir(self.item())
        registro = EventoReserva.objects.get(solicitacao=pedido)
        servico = Mock()
        with patch.dict("sys.modules", {"notificacoes.servicos": servico}), patch(
            "reservas.eventos.apps.is_installed", return_value=True
        ):
            servico.criar_notificacao.side_effect = RuntimeError("indisponível")
            with self.assertRaises(RuntimeError):
                entregar_pendentes()
            registro.refresh_from_db()
            self.assertIsNone(registro.entregue_em)
            servico.criar_notificacao.side_effect = None
            self.assertEqual(entregar_pendentes(), 1)
            self.assertEqual(entregar_pendentes(), 0)
            dados = servico.criar_notificacao.call_args.kwargs
            self.assertEqual(dados["destinatario"], self.coord)
            self.assertEqual(dados["chave_ocorrencia"], f"reserva:{registro.pk}")
            self.assertEqual(dados["referencia"], f"solicitacao:{pedido.pk}")
