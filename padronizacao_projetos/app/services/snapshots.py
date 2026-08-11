"""Congelamento de indicadores (seção 3.5): a partir dos dados de entrada
correntes do projeto, executa a camada de cálculo e persiste um
`SnapshotIndicadores` + seus `FluxoMensal`, para auditoria e histórico de
decisão. Uma aprovação sempre referencia um snapshot já congelado — nunca
recalcula em cima de dados que podem mudar depois.
"""
from __future__ import annotations

from sqlalchemy.orm import Session

from app.models import FluxoMensal, Projeto, SnapshotIndicadores
from app.services.calculo_financeiro import calcular_projeto


def gerar_snapshot(session: Session, projeto: Projeto) -> SnapshotIndicadores:
    if projeto.parametro is None:
        raise ValueError("Projeto sem parâmetros de cálculo cadastrados (aba Entrada de Dados).")

    resultado = calcular_projeto(
        parametro=projeto.parametro,
        fontes=projeto.fontes_recurso,
        membros=projeto.membros_equipe,
        gastos=projeto.gastos,
        receitas=projeto.receitas,
    )
    ind = resultado.indicadores

    snapshot = SnapshotIndicadores(
        projeto_id=projeto.id,
        investimento_total=ind.investimento_total,
        receita_bruta_total=ind.receita_bruta_total,
        impostos_totais=ind.impostos_totais,
        resultado_acumulado=ind.resultado_acumulado,
        payback_simples_meses=ind.payback_simples_meses,
        payback_descontado_meses=ind.payback_descontado_meses,
        roi_12m=ind.roi_12m,
        roi_24m=ind.roi_24m,
        wacc_aa=ind.wacc_aa,
        vpl=ind.vpl,
        tir_mensal=ind.tir_mensal,
        tir_anual=ind.tir_anual,
        nopat_anual_aprox=ind.nopat_anual_aprox,
        eva_anual_aprox=ind.eva_anual_aprox,
        necessidade_maxima_caixa=ind.necessidade_maxima_caixa,
        capital_suficiente=ind.capital_suficiente,
    )
    session.add(snapshot)
    session.flush()  # obtém snapshot.id sem precisar de commit ainda

    for linha in resultado.fluxo_mensal:
        session.add(
            FluxoMensal(
                snapshot_id=snapshot.id,
                mes=linha.mes,
                receita_bruta=linha.receita_bruta,
                impostos=linha.impostos,
                receita_liquida=linha.receita_liquida,
                custo_equipe=linha.custo_equipe,
                demais_gastos=linha.demais_gastos,
                total_saidas=linha.total_saidas,
                fluxo_liquido=linha.fluxo_liquido,
                fluxo_acumulado=linha.fluxo_acumulado,
                fluxo_descontado=linha.fluxo_descontado,
                acumulado_descontado=linha.acumulado_descontado,
            )
        )

    session.commit()
    return snapshot
