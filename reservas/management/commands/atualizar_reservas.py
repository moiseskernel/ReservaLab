from django.core.management.base import BaseCommand

from reservas.eventos import entregar_pendentes
from reservas.prazos import reconciliar


class Command(BaseCommand):
    help = "Atualiza prazos dos blocos e entrega eventos pendentes quando o serviço estiver instalado."

    def handle(self, **opcoes):
        self.stdout.write(f"Estados atualizados: {reconciliar()}. Eventos reenviados: {entregar_pendentes()}.")
