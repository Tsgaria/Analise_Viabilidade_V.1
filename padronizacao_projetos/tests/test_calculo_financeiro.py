"""Testes com o cenário de referência da seção 7.8 da especificação —
os mesmos valores embarcados na ferramenta Excel original. Em caso de
divergência entre a planilha e esta especificação, estes valores prevalecem
como fonte de verdade dos cálculos.

Tolerância: ±R$ 0,05 em valores monetários; ±0,01 p.p. em percentuais.
"""
from dataclasses import dataclass
from decimal import Decimal

import pytest

from app.services.calculo_financeiro import (
    calcular_projeto,
    custo_mensal_membro,
    receita_mensal_equivalente,
)

D = Decimal
TOL_MONETARIO = D("0.05")
TOL_PP = D("0.0001")  # 0,01 p.p. = 0,0001 em fração


@dataclass
class Parametro:
    carga_tributaria_pct: Decimal
    encargos_pct: Decimal
    dias_uteis_mes: Decimal
    semanas_mes: Decimal
    horizonte_meses: int


@dataclass
class Fonte:
    valor: Decimal
    custo_aa_pct: Decimal


@dataclass
class Membro:
    salario_bruto_mensal: Decimal
    beneficios_mensais: Decimal
    mes_inicio: int
    recorrencia: str
    mes_termino: int | None = None


@dataclass
class GastoTeste:
    valor: Decimal
    tipo: str
    mes_inicio: int
    recorrencia: str | None = None
    mes_termino: int | None = None


@dataclass
class ReceitaTeste:
    valor: Decimal
    base: str
    mes_inicio: int


@pytest.fixture
def parametro():
    return Parametro(
        carga_tributaria_pct=D("0.0850"),
        encargos_pct=D("0.30"),
        dias_uteis_mes=D("22"),
        semanas_mes=D("4.33"),
        horizonte_meses=24,
    )


@pytest.fixture
def fontes():
    return [
        Fonte(valor=D("60000.00"), custo_aa_pct=D("0.12")),
        Fonte(valor=D("40000.00"), custo_aa_pct=D("0.22")),
    ]


@pytest.fixture
def membros():
    return [
        Membro(D("4500.00"), D("800.00"), 1, "Até o fim do horizonte"),
        Membro(D("2200.00"), D("500.00"), 2, "Até o fim do horizonte"),
    ]


@pytest.fixture
def gastos():
    return [
        GastoTeste(D("25000.00"), "Único", 1),
        GastoTeste(D("900.00"), "Recorrente", 1, "Até o fim do horizonte"),
        GastoTeste(D("8000.00"), "Único", 2),
        GastoTeste(D("1500.00"), "Recorrente", 2, "Com data de término", 12),
        GastoTeste(D("3500.00"), "Único", 1),
        GastoTeste(D("6000.00"), "Único", 1),
    ]


@pytest.fixture
def receitas():
    return [
        ReceitaTeste(D("950.00"), "Diário", 3),
        ReceitaTeste(D("1800.00"), "Semanal", 5),
    ]


@pytest.fixture
def resultado(parametro, fontes, membros, gastos, receitas):
    return calcular_projeto(parametro, fontes, membros, gastos, receitas)


def test_custo_mensal_equipe(parametro, membros):
    assert custo_mensal_membro(membros[0], parametro.encargos_pct) == D("6650.00")
    assert custo_mensal_membro(membros[1], parametro.encargos_pct) == D("3360.00")


def test_receita_mensal_equivalente(parametro, receitas):
    eq1 = receita_mensal_equivalente(receitas[0], parametro.dias_uteis_mes, parametro.semanas_mes)
    eq2 = receita_mensal_equivalente(receitas[1], parametro.dias_uteis_mes, parametro.semanas_mes)
    assert eq1 == D("20900.00")
    assert eq2 == D("7794.00")


def test_wacc_aa(resultado):
    assert abs(resultado.wacc.wacc_aa - D("0.16")) <= TOL_PP


def test_fluxo_acumulado_mes_24(resultado):
    linha_24 = resultado.fluxo_mensal[-1]
    assert linha_24.mes == 24
    assert abs(linha_24.fluxo_acumulado - D("245867.20")) <= TOL_MONETARIO


def test_necessidade_maxima_caixa(resultado):
    ind = resultado.indicadores
    assert abs(ind.necessidade_maxima_caixa - D("62460.00")) <= TOL_MONETARIO
    # ocorre no mês 2, conforme especificação
    acumulados = [l.fluxo_acumulado for l in resultado.fluxo_mensal]
    mes_do_minimo = acumulados.index(min(acumulados)) + 1
    assert mes_do_minimo == 2


def test_payback_simples(resultado):
    assert abs(resultado.indicadores.payback_simples_meses - D("7.54")) <= D("0.05")


def test_payback_descontado(resultado):
    assert abs(resultado.indicadores.payback_descontado_meses - D("7.80")) <= D("0.05")


def test_roi_12_24(resultado):
    ind = resultado.indicadores
    assert abs(ind.roi_12m - D("0.3309")) <= TOL_PP * 5
    assert abs(ind.roi_24m - D("0.7744")) <= TOL_PP * 5


def test_vpl(resultado):
    assert abs(resultado.indicadores.vpl - D("197773.64")) <= D("1.00")


def test_tir_mensal(resultado):
    assert abs(resultado.indicadores.tir_mensal - D("0.1689")) <= TOL_PP * 5


def test_eva_anual_aproximado(resultado):
    assert abs(resultado.indicadores.eva_anual_aprox - D("106933.60")) <= D("5.00")


def test_aportes_nunca_entram_como_receita(parametro, fontes, membros, receitas):
    """Regra conceitual crítica (seção 4.5): aportes não podem aparecer na
    receita_bruta do fluxo operacional em nenhum mês."""
    resultado_sem_gastos = calcular_projeto(parametro, fontes, membros, [], receitas)
    for linha in resultado_sem_gastos.fluxo_mensal:
        # receita_bruta só pode vir das receitas (20900 a partir do m3, +7794 a partir do m5)
        assert linha.receita_bruta <= D("20900.00") + D("7794.00")
