"""Geração do PDF do Resumo Executivo (seção 6.7) via reportlab — puro
Python, sem dependência de binário nativo externo (WeasyPrint exigiria GTK,
indisponível neste ambiente Windows sem instalação de sistema).

Regras inegociáveis implementadas aqui:
  - A4 retrato, margens 20 mm superior/inferior · 18 mm laterais
  - Century Gothic (substituto embarcado) mínimo 11 pt, embarcada no PDF
  - Logomarca (variante de fundo branco) e rodapé repetidos em toda página
  - Gráfico como imagem única, nunca cortada entre páginas
  - Bloco de assinaturas indivisível, com as medidas mínimas da seção 6.7
"""
from __future__ import annotations

import os
from io import BytesIO

from PIL import Image as PILImage
from reportlab.lib import colors
from reportlab.lib.enums import TA_CENTER, TA_LEFT
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle
from reportlab.lib.units import mm
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.platypus import (
    BaseDocTemplate,
    Frame,
    HRFlowable,
    Image,
    KeepTogether,
    PageTemplate,
    Paragraph,
    Spacer,
    Table,
    TableStyle,
)

from app.config import BASE_DIR
from app.services.calculo_financeiro import AVISO_EVA_APROXIMADO
from app.services.grafico import gerar_grafico_png
from app.utils.formatacao import format_meses, format_moeda, format_percentual

FONTS_DIR = os.path.join(BASE_DIR, "app", "web", "static", "fonts")
IMG_DIR = os.path.join(BASE_DIR, "app", "web", "static", "img")

AMARELO = colors.HexColor("#F5B219")
PRETO = colors.HexColor("#000000")
CINZA_ESCURO = colors.HexColor("#595959")
CINZA_MEDIO = colors.HexColor("#7F7F7F")
CINZA_BG = colors.HexColor("#F2F2F2")

MARGEM_SUP_INF = 20 * mm
MARGEM_LAT = 18 * mm
LARGURA_UTIL = A4[0] - 2 * MARGEM_LAT

_FONTES_REGISTRADAS = False


def _registrar_fontes() -> None:
    global _FONTES_REGISTRADAS
    if _FONTES_REGISTRADAS:
        return
    pdfmetrics.registerFont(TTFont("CenturyGothicSub", os.path.join(FONTS_DIR, "CenturyGothicSub-Regular.ttf")))
    pdfmetrics.registerFont(TTFont("CenturyGothicSub-Bold", os.path.join(FONTS_DIR, "CenturyGothicSub-Bold.ttf")))
    pdfmetrics.registerFont(TTFont("CenturyGothicSub-Italic", os.path.join(FONTS_DIR, "CenturyGothicSub-Italic.ttf")))
    pdfmetrics.registerFont(
        TTFont("CenturyGothicSub-BoldItalic", os.path.join(FONTS_DIR, "CenturyGothicSub-BoldItalic.ttf"))
    )
    pdfmetrics.registerFontFamily(
        "CenturyGothicSub",
        normal="CenturyGothicSub",
        bold="CenturyGothicSub-Bold",
        italic="CenturyGothicSub-Italic",
        boldItalic="CenturyGothicSub-BoldItalic",
    )
    _FONTES_REGISTRADAS = True


def _estilos() -> dict[str, ParagraphStyle]:
    return {
        "titulo": ParagraphStyle("titulo", fontName="CenturyGothicSub-Bold", fontSize=18, leading=22, textColor=PRETO, spaceAfter=6 * mm),
        "bloco_titulo": ParagraphStyle("bloco_titulo", fontName="CenturyGothicSub-Bold", fontSize=13, leading=16, textColor=CINZA_ESCURO, spaceBefore=4 * mm, spaceAfter=2 * mm),
        "corpo": ParagraphStyle("corpo", fontName="CenturyGothicSub", fontSize=11, leading=15, textColor=PRETO),
        "ajuda": ParagraphStyle("ajuda", fontName="CenturyGothicSub", fontSize=11, leading=14, textColor=CINZA_MEDIO),
        "numero_chave": ParagraphStyle("numero_chave", fontName="CenturyGothicSub-Bold", fontSize=14, leading=17, textColor=PRETO),
        "rotulo": ParagraphStyle("rotulo", fontName="CenturyGothicSub", fontSize=11, leading=13, textColor=CINZA_ESCURO),
        "aviso": ParagraphStyle("aviso", fontName="CenturyGothicSub", fontSize=11, leading=14, textColor=CINZA_ESCURO),
        "assinatura_rotulo": ParagraphStyle("assinatura_rotulo", fontName="CenturyGothicSub-Bold", fontSize=11, leading=14, textColor=PRETO),
        "assinatura_dado": ParagraphStyle("assinatura_dado", fontName="CenturyGothicSub", fontSize=11, leading=14, textColor=PRETO),
    }


def _cabecalho_rodape(empresa, projeto):
    logo_path = None
    if empresa.logo_path:
        candidato = os.path.join(BASE_DIR, "app", "web", "static", empresa.logo_path)
        if os.path.exists(candidato):
            logo_path = candidato

    logo_largura = logo_altura = None
    if logo_path:
        with PILImage.open(logo_path) as im:
            proporcao = im.width / im.height
        logo_altura = 15 * mm  # 1,5 cm — seção 6.7
        logo_largura = logo_altura * proporcao

    def on_page(canvas, doc):
        canvas.saveState()
        pagina_altura = A4[1]
        pagina_largura = A4[0]

        # Cabeçalho — sempre variante de fundo branco (seção 6.7)
        topo_y = pagina_altura - MARGEM_SUP_INF
        if logo_path:
            canvas.drawImage(
                logo_path,
                MARGEM_LAT,
                topo_y + (MARGEM_SUP_INF - logo_altura) / 2,
                width=logo_largura,
                height=logo_altura,
                preserveAspectRatio=True,
                mask="auto",
            )
            texto_x = MARGEM_LAT + logo_largura + 4 * mm
        else:
            canvas.setFont("CenturyGothicSub-Bold", 13)
            canvas.drawString(MARGEM_LAT, topo_y + MARGEM_SUP_INF / 2 - 4, empresa.razao_social)
            texto_x = MARGEM_LAT + 60 * mm

        canvas.setFont("CenturyGothicSub-Bold", 12)
        canvas.drawString(texto_x, topo_y + MARGEM_SUP_INF / 2 + 2, projeto.nome)
        canvas.setFont("CenturyGothicSub", 11)
        info = f"Versão {projeto.versao_documento or '—'} · {projeto.data_elaboracao.strftime('%d/%m/%Y') if projeto.data_elaboracao else '—'}"
        canvas.drawString(texto_x, topo_y + MARGEM_SUP_INF / 2 - 10, info)

        # Rodapé — seção 6.3, em todas as páginas, 11 pt, cinza médio, centralizado
        canvas.setFont("CenturyGothicSub", 11)
        canvas.setFillColor(CINZA_MEDIO)
        canvas.drawCentredString(pagina_largura / 2, MARGEM_SUP_INF / 2, empresa.rodape_impressao)

        canvas.restoreState()

    return on_page


def _bloco_identificacao(projeto, estilos) -> Table:
    linhas = [
        ("Projeto", projeto.nome),
        ("Responsável", projeto.responsavel or "—"),
        ("Área/Departamento", projeto.area_departamento or "—"),
        ("Data de elaboração", projeto.data_elaboracao.strftime("%d/%m/%Y") if projeto.data_elaboracao else "—"),
        ("Versão do documento", projeto.versao_documento or "—"),
        ("Status", projeto.status),
    ]
    dados = [
        [Paragraph(f"<b>{rotulo}:</b>", estilos["rotulo"]), Paragraph(str(valor), estilos["corpo"])]
        for rotulo, valor in linhas
    ]
    tabela = Table(dados, colWidths=[45 * mm, LARGURA_UTIL - 45 * mm])
    tabela.setStyle(TableStyle([
        ("VALIGN", (0, 0), (-1, -1), "TOP"),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 2 * mm),
        ("TOPPADDING", (0, 0), (-1, -1), 0),
    ]))
    return tabela


def _bloco_numeros_chave(snapshot, estilos) -> Table:
    itens = [
        ("Investimento total", format_moeda(snapshot.investimento_total)),
        ("Payback simples", format_meses(snapshot.payback_simples_meses)),
        ("Payback descontado", format_meses(snapshot.payback_descontado_meses)),
        ("ROI 12m / 24m", f"{format_percentual(snapshot.roi_12m) if snapshot.roi_12m is not None else '—'} / {format_percentual(snapshot.roi_24m) if snapshot.roi_24m is not None else '—'}"),
        ("VPL", format_moeda(snapshot.vpl)),
        ("TIR anual", format_percentual(snapshot.tir_anual) if snapshot.tir_anual is not None else "—"),
        ("EVA anual aproximado", format_moeda(snapshot.eva_anual_aprox)),
        ("WACC a.a.", format_percentual(snapshot.wacc_aa)),
    ]
    largura_col = LARGURA_UTIL / 2
    linhas = []
    for i in range(0, len(itens), 2):
        par = itens[i : i + 2]
        celula = []
        for rotulo, valor in par:
            celula.append(
                Table(
                    [[Paragraph(rotulo, estilos["rotulo"])], [Paragraph(valor, estilos["numero_chave"])]],
                    colWidths=[largura_col - 4 * mm],
                )
            )
        linhas.append(celula)
    tabela = Table(linhas, colWidths=[largura_col, largura_col])
    tabela.setStyle(TableStyle([
        ("VALIGN", (0, 0), (-1, -1), "TOP"),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 4 * mm),
        ("BACKGROUND", (0, 0), (-1, -1), CINZA_BG),
        ("LEFTPADDING", (0, 0), (-1, -1), 3 * mm),
        ("TOPPADDING", (0, 0), (-1, -1), 3 * mm),
    ]))
    return tabela


def _bloco_assinaturas(projeto, snapshot, estilos) -> KeepTogether:
    gutter = 15 * mm
    largura_col = (LARGURA_UTIL - gutter) / 2

    def coluna(rotulo_papel: str, nome: str):
        return [
            Spacer(1, 25 * mm),
            HRFlowable(width=max(70 * mm, largura_col - 4 * mm), thickness=0.75, color=PRETO),
            Spacer(1, 2 * mm),
            Paragraph(rotulo_papel, estilos["assinatura_rotulo"]),
            Paragraph(f"Nome: {nome}", estilos["assinatura_dado"]),
            Paragraph("Data: ____/____/______", estilos["assinatura_dado"]),
        ]

    col_esquerda = coluna("Responsável pelo Projeto", projeto.responsavel or "_______________________")
    col_direita = coluna("Gestão da Empresa", "_______________________")

    tabela = Table(
        [[col_esquerda, "", col_direita]],
        colWidths=[largura_col, gutter, largura_col],
    )
    tabela.setStyle(TableStyle([("VALIGN", (0, 0), (-1, -1), "TOP")]))

    referencia = Paragraph(
        f"Documento gerado a partir do snapshot nº {snapshot.id} de {snapshot.gerado_em.strftime('%d/%m/%Y %H:%M')}.",
        estilos["ajuda"],
    )
    return KeepTogether([Paragraph("Assinaturas", estilos["bloco_titulo"]), tabela, Spacer(1, 4 * mm), referencia])


def gerar_pdf_resumo_executivo(projeto, snapshot, empresa) -> bytes:
    _registrar_fontes()
    estilos = _estilos()

    buffer = BytesIO()
    doc = BaseDocTemplate(
        buffer,
        pagesize=A4,
        topMargin=MARGEM_SUP_INF,
        bottomMargin=MARGEM_SUP_INF,
        leftMargin=MARGEM_LAT,
        rightMargin=MARGEM_LAT,
        title=f"Resumo Executivo — {projeto.nome}",
    )
    frame = Frame(MARGEM_LAT, MARGEM_SUP_INF, LARGURA_UTIL, A4[1] - 2 * MARGEM_SUP_INF, id="principal")
    doc.addPageTemplates([PageTemplate(id="pagina", frames=[frame], onPage=_cabecalho_rodape(empresa, projeto))])

    linhas_fluxo = sorted(snapshot.fluxos_mensais, key=lambda l: l.mes)
    from app.services.calculo_financeiro import LinhaFluxoMensal

    linhas_dataclass = [
        LinhaFluxoMensal(
            mes=l.mes,
            receita_bruta=l.receita_bruta,
            impostos=l.impostos,
            receita_liquida=l.receita_liquida,
            custo_equipe=l.custo_equipe,
            demais_gastos=l.demais_gastos,
            total_saidas=l.total_saidas,
            fluxo_liquido=l.fluxo_liquido,
            fluxo_acumulado=l.fluxo_acumulado,
            fluxo_descontado=l.fluxo_descontado,
            acumulado_descontado=l.acumulado_descontado,
        )
        for l in linhas_fluxo
    ]
    png_bytes = gerar_grafico_png(linhas_dataclass, largura_mm=174, altura_mm=110)
    imagem_grafico = Image(BytesIO(png_bytes), width=174 * mm, height=110 * mm)

    total_aportado = sum((f.valor for f in projeto.fontes_recurso), type(snapshot.investimento_total)(0))
    alerta_caixa = (
        Paragraph("Capital aportado suficiente para a necessidade máxima de caixa.", estilos["corpo"])
        if snapshot.capital_suficiente
        else Paragraph("<b>Capital aportado insuficiente para a necessidade de caixa.</b>", estilos["corpo"])
    )

    story = [
        Paragraph("Resumo Executivo", estilos["titulo"]),
        Paragraph(
            f"Documento gerado a partir do snapshot nº {snapshot.id} de {snapshot.gerado_em.strftime('%d/%m/%Y %H:%M')}.",
            estilos["ajuda"],
        ),
        Spacer(1, 4 * mm),
        Paragraph("Identificação", estilos["bloco_titulo"]),
        _bloco_identificacao(projeto, estilos),
    ]

    if projeto.premissa:
        story += [
            Paragraph("Síntese das premissas", estilos["bloco_titulo"]),
            Paragraph(f"<b>Justificativa:</b> {projeto.premissa.justificativa or '—'}", estilos["corpo"]),
            Paragraph(f"<b>Melhorias esperadas:</b> {projeto.premissa.melhorias_esperadas or '—'}", estilos["corpo"]),
            Paragraph(
                f"<b>Resultado qualitativo esperado:</b> {projeto.premissa.resultado_qualitativo or '—'}",
                estilos["corpo"],
            ),
        ]

    story += [
        Paragraph("Números-chave", estilos["bloco_titulo"]),
        _bloco_numeros_chave(snapshot, estilos),
        Spacer(1, 2 * mm),
        Paragraph(AVISO_EVA_APROXIMADO, estilos["aviso"]),
    ]

    story.append(
        KeepTogether([Paragraph("Gráfico — Fluxo de Caixa", estilos["bloco_titulo"]), imagem_grafico])
    )

    story.append(
        KeepTogether(
            [
                Paragraph("Verificação de suficiência de caixa", estilos["bloco_titulo"]),
                Paragraph(
                    f"Necessidade máxima de caixa: <b>{format_moeda(snapshot.necessidade_maxima_caixa)}</b> "
                    f"— Total aportado: <b>{format_moeda(total_aportado)}</b>",
                    estilos["corpo"],
                ),
                alerta_caixa,
            ]
        )
    )

    story.append(Spacer(1, 6 * mm))
    story.append(_bloco_assinaturas(projeto, snapshot, estilos))

    doc.build(story)
    return buffer.getvalue()
