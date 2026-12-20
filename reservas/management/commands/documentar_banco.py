from pathlib import Path

from django.apps import apps
from django.conf import settings
from django.core.management.base import BaseCommand, CommandError
from django.db import connection, models


def propriedades(campo):
    notas = []
    if campo.primary_key:
        notas.append("PK")
    elif campo.unique:
        notas.append("único")
    if campo.is_relation:
        notas.append(f"FK {campo.related_model._meta.db_table} · {campo.remote_field.on_delete.__name__}")
    if campo.has_default():
        notas.append(f"padrão {getattr(campo.default, '__name__', repr(campo.default))}")
    if getattr(campo, "auto_now_add", False):
        notas.append("data de criação")
    if campo.generated:
        notas.append("gerado pelo MySQL")
    if campo.choices:
        notas.append(", ".join(str(k) for k, _ in campo.flatchoices))
    if campo.db_index:
        notas.append("índice")
    return " · ".join(notas) or "—"


def documentar():
    modulos = {"usuarios", "laboratorios", "reservas", "notificacoes", "relatorios"}
    tabelas = sorted((m for m in apps.get_models(include_auto_created=True)
                      if m._meta.app_label in modulos), key=lambda m: m._meta.db_table)
    linhas = ["# Banco de dados do ReservaLab", "",
              "Documento gerado por `manage.py documentar_banco` a partir dos modelos instalados. "
              "Inclui as tabelas da aplicação e as associações com o Django. "
              "As estruturas internas de autenticação, conteúdo, sessões e migrações pertencem ao framework.",
              "", "## DER", "", "```mermaid", "erDiagram"]
    for modelo in tabelas:
        origem = modelo._meta.db_table
        linhas.append(f"  {origem}")
        for campo in modelo._meta.local_fields:
            if campo.is_relation:
                pai = campo.related_model._meta.db_table
                vinculo = ("|o" if campo.null else "||") + "--" + ("o|" if campo.unique else "o{")
                linhas.append(f"  {pai} {vinculo} {origem} : {campo.name}")
    linhas.extend(["```", "", "## Modelo lógico", ""])
    for modelo in tabelas:
        meta = modelo._meta
        colunas = ", ".join(c.column + (" PK" if c.primary_key else " FK" if c.is_relation else "")
                            for c in meta.local_fields)
        linhas.append(f"- **{meta.db_table}** ({colunas})")
    linhas.extend(["", "## Dicionário físico e restrições", "",
                   "Tipos MySQL InnoDB em utf8mb4. Datas e horas de aula seguem America/Fortaleza. "
                   "Instantes com fuso são persistidos em UTC. A hora final é calculada somando uma hora ao início. "
                   "A configuração contém uma linha com chave 1. A coordenação ativa gera 1 e as demais contas geram NULL. "
                   "Nomes salvos na solicitação e no bloco preservam os dados acadêmicos da época. "
                   "As ocupações são transitórias e os blocos encerrados permanecem no histórico.", ""])
    for modelo in tabelas:
        meta = modelo._meta
        linhas.extend([f"### {meta.db_table}", "", "| Coluna | Tipo | Aceita NULL | Definições |",
                       "|---|---|---|---|"])
        for campo in meta.local_fields:
            tipo = campo.db_type(connection)
            linhas.append(f"| {campo.column} | {tipo} | {'sim' if campo.null else 'não'} | {propriedades(campo)} |")
        linhas.append("")
        for indice in meta.indexes:
            linhas.append(f"- Índice {indice.name} em {', '.join(indice.fields)}")
        for grupo in meta.unique_together:
            linhas.append(f"- Combinação única em {', '.join(grupo)}")
        for regra in meta.constraints:
            if isinstance(regra, models.UniqueConstraint):
                linhas.append(f"- {regra.name} exige combinação única em {', '.join(regra.fields)}")
            else:
                linhas.append(f"- {regra.name} exige `{regra.condition}`")
        if linhas[-1]:
            linhas.append("")
    return "\n".join(linhas).rstrip() + "\n"


class Command(BaseCommand):
    help = "Gera ou confere DER, modelo lógico e dicionário de dados."

    def add_arguments(self, parser):
        parser.add_argument("--conferir", action="store_true")

    def handle(self, **opcoes):
        destino = Path(settings.BASE_DIR) / "docs/16_BANCO_SPRINT_2.md"
        texto = documentar()
        if opcoes["conferir"]:
            if not destino.exists() or destino.read_text(encoding="utf8") != texto:
                raise CommandError("Atualize o dicionário com documentar_banco.")
        else:
            destino.write_text(texto, encoding="utf8")
        self.stdout.write("Modelo e dicionário conferidos.")
