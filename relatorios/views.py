from html import escape
from io import BytesIO

from django.contrib.auth.decorators import login_required
from django.core.exceptions import PermissionDenied, ValidationError
from django.http import HttpResponse
from django.shortcuts import render
from django.utils import timezone
from django.views.decorators.http import require_GET
from reportlab.lib import colors
from reportlab.lib.pagesizes import A4, landscape
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import mm
from reportlab.platypus import Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle

from reservas.consultas import consultar
from .forms import FiltrosRelatorio


def _consultar_filtrado(pessoa, geral, dados):
    return consultar(
        pessoa,
        geral=geral,
        de=dados.get("de"),
        ate=dados.get("ate"),
        laboratorio=dados.get("laboratorio"),
        professor=dados.get("professor") if geral else None,
        disciplina=dados.get("disciplina"),
        situacao=dados.get("situacao") or None,
    )


def _pdf(pessoa, geral, dados, registros):
    memoria = BytesIO()
    documento = SimpleDocTemplate(
        memoria, pagesize=landscape(A4), rightMargin=12 * mm, leftMargin=12 * mm,
        topMargin=12 * mm, bottomMargin=12 * mm, title="Relatório ReservaLab",
        author="ReservaLab",
    )
    estilos = getSampleStyleSheet()
    pequeno = ParagraphStyle("Celula", parent=estilos["BodyText"], fontName="Helvetica", fontSize=7, leading=9)
    titulo = "Relatório geral de reservas" if geral else "Relatório pessoal de reservas"
    filtros = []
    for nome, chave in (("De", "de"), ("Até", "ate"), ("Laboratório", "laboratorio"),
                        ("Professor", "professor"), ("Disciplina", "disciplina"), ("Situação", "situacao")):
        valor = dados.get(chave)
        if valor:
            if chave in {"de", "ate"}:
                valor = valor.strftime("%d/%m/%Y")
            elif chave == "situacao":
                valor = dict(FiltrosRelatorio.base_fields["situacao"].choices).get(valor, valor)
            filtros.append(f"{nome}: {escape(str(valor))}")
    corpo = [Paragraph(escape(titulo), estilos["Title"]),
             Paragraph(f"Emitido em {timezone.localtime():%d/%m/%Y %H:%M} por {escape(pessoa.nome_completo)}", estilos["Normal"]),
             Paragraph("Filtros: " + (" · ".join(filtros) if filtros else "Nenhum"), pequeno), Spacer(1, 5 * mm)]
    linhas = [[Paragraph(c, pequeno) for c in ["Data", "Horário", "Laboratório", "Professor", "Disciplina", "Turma", "Situação", "Motivo"]]]
    for bloco in registros:
        solicitacao = bloco.solicitacao
        dados_linha = [bloco.data.strftime("%d/%m/%Y"),
                       f"{bloco.hora_inicio:%H:%M}–{bloco.hora_fim:%H:%M}",
                       bloco.nome_laboratorio or bloco.laboratorio.nome,
                       solicitacao.nome_professor or solicitacao.usuario.nome_completo,
                       solicitacao.nome_disciplina or solicitacao.disciplina.nome,
                       solicitacao.turma, bloco.get_status_display(),
                       bloco.motivo_recusa or bloco.motivo_cancelamento or "—"]
        linhas.append([Paragraph(escape(str(c)), pequeno) for c in dados_linha])
    if len(linhas) == 1:
        linhas.append([Paragraph("Nenhum registro corresponde aos filtros informados.", pequeno)] + [""] * 7)
    tabela = Table(linhas, repeatRows=1, colWidths=[23*mm, 25*mm, 35*mm, 38*mm, 34*mm, 24*mm, 23*mm, 56*mm])
    tabela.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#17324d")),
        ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
        ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, colors.HexColor("#f1f5f9")]),
        ("GRID", (0, 0), (-1, -1), .3, colors.HexColor("#94a3b8")),
        ("VALIGN", (0, 0), (-1, -1), "TOP"), ("LEFTPADDING", (0, 0), (-1, -1), 4),
        ("RIGHTPADDING", (0, 0), (-1, -1), 4), ("TOPPADDING", (0, 0), (-1, -1), 4),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 4),
    ]))
    corpo.append(tabela)
    documento.build(corpo)
    memoria.seek(0)
    nome = "geral" if geral else "pessoal"
    return HttpResponse(memoria.getvalue(), content_type="application/pdf", headers={
        "Content-Disposition": f'attachment; filename="reservalab-{nome}-{timezone.localdate():%Y%m%d}.pdf"',
        "Cache-Control": "private, no-store", "X-Content-Type-Options": "nosniff",
    })


@login_required
@require_GET
def pessoal(request):
    formulario = FiltrosRelatorio(request.GET or None)
    formulario.fields.pop("professor")
    contexto = {"titulo": "Relatório pessoal", "formulario": formulario, "geral": False}
    if formulario.is_valid() and request.GET.get("pdf") == "1":
        try:
            registros = _consultar_filtrado(request.user, False, formulario.cleaned_data)
        except ValidationError as erro:
            formulario.add_error(None, erro)
        else:
            return _pdf(request.user, False, formulario.cleaned_data, registros)
    return render(request, "relatorios/formulario.html", contexto)


@login_required
@require_GET
def geral(request):
    if not request.user.coordenador:
        raise PermissionDenied
    formulario = FiltrosRelatorio(request.GET or None)
    contexto = {"titulo": "Relatório geral", "formulario": formulario, "geral": True}
    if formulario.is_valid() and request.GET.get("pdf") == "1":
        try:
            registros = _consultar_filtrado(request.user, True, formulario.cleaned_data)
        except ValidationError as erro:
            formulario.add_error(None, erro)
        else:
            return _pdf(request.user, True, formulario.cleaned_data, registros)
    return render(request, "relatorios/formulario.html", contexto)
