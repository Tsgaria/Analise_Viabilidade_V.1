"""Gráfico combinado (barras de entradas/saídas + linha de fluxo acumulado
em eixo secundário) — seção 6.4 (aba Fluxo de Caixa, interativo via
Plotly.js embarcado localmente) e seção 6.7 (imagem PNG única no PDF do
Resumo Executivo, via matplotlib/Agg — não depende de subprocesso/browser).
"""
from __future__ import annotations

import io

from app.services.calculo_financeiro import LinhaFluxoMensal

AMARELO = "#F5B219"
PRETO = "#000000"
CINZA_MEDIO = "#7F7F7F"


def montar_dados_grafico(fluxo: list[LinhaFluxoMensal]) -> dict:
    """Dados crus (float) consumidos pelo Plotly.js na tela — seção 6.4."""
    return {
        "meses": [l.mes for l in fluxo],
        "entradas": [float(l.receita_bruta) for l in fluxo],
        "saidas": [float(-l.total_saidas) for l in fluxo],
        "fluxo_acumulado": [float(l.fluxo_acumulado) for l in fluxo],
    }


def gerar_grafico_png(fluxo: list[LinhaFluxoMensal], largura_mm: float = 174, altura_mm: float = 110) -> bytes:
    """PNG para uso no PDF (seção 6.7): largura máx. 174 mm, altura máx. ≈110 mm."""
    import matplotlib

    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    dados = montar_dados_grafico(fluxo)
    largura_pol = largura_mm / 25.4
    altura_pol = altura_mm / 25.4

    fig, ax1 = plt.subplots(figsize=(largura_pol, altura_pol), dpi=200)
    ax1.bar(dados["meses"], dados["entradas"], color=AMARELO, label="Entradas", width=0.6)
    ax1.bar(dados["meses"], dados["saidas"], color=CINZA_MEDIO, label="Saídas", width=0.6)
    ax1.set_xlabel("Mês", fontsize=8)
    ax1.set_ylabel("R$ (mês)", fontsize=8)
    ax1.tick_params(axis="both", labelsize=7)
    ax1.axhline(0, color=PRETO, linewidth=0.6)

    ax2 = ax1.twinx()
    ax2.plot(
        dados["meses"],
        dados["fluxo_acumulado"],
        color=PRETO,
        linewidth=1.6,
        marker="o",
        markersize=2.5,
        label="Fluxo acumulado",
    )
    ax2.set_ylabel("Fluxo acumulado (R$)", fontsize=8)
    ax2.tick_params(axis="both", labelsize=7)

    linhas1, rotulos1 = ax1.get_legend_handles_labels()
    linhas2, rotulos2 = ax2.get_legend_handles_labels()
    ax1.legend(linhas1 + linhas2, rotulos1 + rotulos2, loc="upper center", bbox_to_anchor=(0.5, -0.18), ncol=3, fontsize=7, frameon=False)

    fig.tight_layout()
    buffer = io.BytesIO()
    fig.savefig(buffer, format="png")
    plt.close(fig)
    buffer.seek(0)
    return buffer.getvalue()
