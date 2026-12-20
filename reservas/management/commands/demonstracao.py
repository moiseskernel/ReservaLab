from datetime import datetime, time, timedelta

from django.conf import settings
from django.core.management.base import BaseCommand, CommandError
from django.db import IntegrityError, transaction
from django.utils import timezone

from laboratorios.models import Laboratorio
from reservas.models import Bloqueio, Configuracao, Ocupacao, PeriodoLetivo, Reserva, Solicitacao
from usuarios.models import Disciplina, Usuario, Vinculo


class Command(BaseCommand):
    help = "Preenche uma base de demonstração vazia. Contas começam sem senha utilizável."

    def handle(self, **opcoes):
        if not settings.DEMONSTRACAO:
            raise CommandError("Ative DEMONSTRACAO apenas em uma base de exemplos.")
        try:
            with transaction.atomic():
                self.criar()
        except IntegrityError as erro:
            raise CommandError("Conflito na demonstração. Nenhuma mudança aplicada.") from erro

    def criar(self):
        Configuracao.objects.get_or_create(pk=1)
        if not PeriodoLetivo.objects.exists():
            hoje = timezone.localdate()
            PeriodoLetivo.objects.create(
                nome="Período de demonstração", inicio=hoje - timedelta(days=30),
                fim=hoje + timedelta(days=120),
            )
        if Usuario.objects.filter(username="coord.demo", perfil="coordenador").exists():
            self.stdout.write("Demonstração já provisionada. Dados mantidos.")
            return
        if Usuario.objects.exists() or Laboratorio.objects.exists() or Disciplina.objects.exists():
            raise CommandError("Use uma base vazia e exclusiva para demonstração.")

        pessoas = []
        for login, nome, perfil in [
            ("coord.demo", "Mike", "coordenador"),
            ("prof.demo", "José Neto", "professor"),
            ("docente.demo", "Clara Freitas", "professor"),
        ]:
            pessoas.append(Usuario.objects.create_user(
                username=login, nome_completo=nome, email=f"{login}@{settings.DOMINIO_EMAIL}",
                perfil=perfil, status="ativa", password=None,
            ))

        agora = timezone.localtime()
        disciplinas = []
        for numero, nome in enumerate(["Banco de Dados", "Programação Web", "Redes de Computadores"], 1):
            disciplina = Disciplina.objects.create(codigo=f"INF0{numero}", nome=nome)
            disciplinas.append(disciplina)
            for pessoa in pessoas:
                Vinculo.objects.create(usuario=pessoa, disciplina=disciplina,
                                       status="aprovado", data_decisao=agora)

        labs = []
        for numero, (nome, lugares, recursos) in enumerate([
            ("Desenvolvimento", 30, "Projetor, quadro branco e IDEs"),
            ("Redes", 24, "Roteadores, switches e kits de cabeamento"),
            ("Informática", 36, "Projetor e suíte de escritório"),
        ], 1):
            labs.append(Laboratorio.objects.create(
                codigo=f"LAB 0{numero}", nome=nome, capacidade=lugares,
                quantidade_computadores=lugares, localizacao=f"Bloco A, sala 0{numero}",
                descricao=f"Espaço de práticas de {nome.lower()}.", recursos=recursos,
            ))

        # Escolhe quatro dias futuros de aula.
        dia = agora.date()
        for indice in range(4):
            dia += timedelta(days=1)
            if dia.weekday() == 6:
                dia += timedelta(days=1)
            for lab, hora, estado, professor, materia, atividade in [
                (labs[0], 8 + indice, "aprovado", 1, 0, "Modelagem de tabelas"),
                (labs[0], 14 + indice, "pendente", 2, 1, "Oficina de formulários"),
                (labs[1], 19, "aprovado", 2, 2, "Configuração de redes locais"),
            ]:
                pedido = Solicitacao.objects.create(
                    usuario=pessoas[professor], disciplina=disciplinas[materia],
                    nome_professor=pessoas[professor].nome_completo, nome_disciplina=disciplinas[materia].nome,
                    turma="Informática 2A", descricao_atividade=atividade,
                )
                dados = dict(laboratorio=lab, data=dia, hora_inicio=time(hora))
                reserva = Reserva.objects.create(**dados, solicitacao=pedido, status=estado, nome_laboratorio=str(lab),
                                                 data_decisao=agora if estado == "aprovado" else None)
                Ocupacao.objects.create(**dados, reserva=reserva)
            inicio = timezone.make_aware(datetime.combine(dia, time(18)))
            bloqueio = Bloqueio.objects.create(laboratorio=labs[0], inicio=inicio,
                                               fim=inicio + timedelta(hours=1),
                                               justificativa="Manutenção dos computadores")
            Ocupacao.objects.create(laboratorio=labs[0], data=dia, hora_inicio=time(18),
                                    bloqueio=bloqueio)
        self.stdout.write(f"Demonstração criada até {dia:%d/%m/%Y}. Defina senhas com changepassword.")
