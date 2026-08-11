"""Camada de serviços de cálculo financeiro (seção 4 da especificação).

Funções puras: recebem os objetos de entrada do projeto (parâmetros, fontes
de recurso, equipe, gastos, receitas — instâncias ORM ou qualquer objeto com
os mesmos atributos) e devolvem dataclasses. Nenhuma regra de cálculo deve
viver na camada de apresentação.

`Decimal` para todo valor monetário/percentual; `float` apenas na chamada a
`numpy_financial.irr` (TIR), conforme exigido pela especificação.

Regra conceitual crítica (seção 4.5): aportes (`fonte_recurso`) JAMAIS
entram no fluxo operacional como receita — servem só para (a) verificação de
suficiência de caixa e (b) WACC/EVA.
"""
from __future__ import annotations

from dataclasses import dataclass, field
from decimal import Decimal, getcontext
from typing import Iterable, Protocol, Sequence

import numpy_financial as nf

getcontext().prec = 28

ZERO = Decimal("0")
UM = Decimal("1")
DOZE = Decimal("12")

RECORRENCIA_ATE_O_FIM = "Até o fim do horizonte"
RECORRENCIA_COM_TERMINO = "Com data de término"
TIPO_GASTO_UNICO = "Único"
TIPO_GASTO_RECORRENTE = "Recorrente"
BASE_DIARIA = "Diário"
BASE_SEMANAL = "Semanal"
BASE_MENSAL = "Mensal"


# --------------------------------------------------------------------------
# Protocolos estruturais — qualquer objeto (ORM ou de teste) com estes
# atributos serve de entrada, sem acoplar os cálculos ao SQLAlchemy.
# --------------------------------------------------------------------------
class ParametroLike(Protocol):
    carga_tributaria_pct: Decimal
    encargos_pct: Decimal
    dias_uteis_mes: Decimal
    semanas_mes: Decimal
    horizonte_meses: int


class FonteRecursoLike(Protocol):
    valor: Decimal
    custo_aa_pct: Decimal


class MembroEquipeLike(Protocol):
    salario_bruto_mensal: Decimal
    beneficios_mensais: Decimal
    mes_inicio: int
    recorrencia: str
    mes_termino: int | None


class GastoLike(Protocol):
    valor: Decimal
    tipo: str
    mes_inicio: int
    recorrencia: str | None
    mes_termino: int | None


class ReceitaLike(Protocol):
    valor: Decimal
    base: str
    mes_inicio: int


# --------------------------------------------------------------------------
# Dataclasses de saída
# --------------------------------------------------------------------------
@dataclass(frozen=True)
class WaccResultado:
    total_aportado: Decimal
    wacc_aa: Decimal
    wacc_mensal: Decimal


@dataclass(frozen=True)
class LinhaFluxoMensal:
    mes: int
    receita_bruta: Decimal
    impostos: Decimal
    receita_liquida: Decimal
    custo_equipe: Decimal
    demais_gastos: Decimal
    total_saidas: Decimal
    fluxo_liquido: Decimal
    fluxo_acumulado: Decimal
    fluxo_descontado: Decimal
    acumulado_descontado: Decimal


@dataclass(frozen=True)
class Indicadores:
    investimento_total: Decimal
    receita_bruta_total: Decimal
    impostos_totais: Decimal
    resultado_acumulado: Decimal
    payback_simples_meses: Decimal | None
    payback_descontado_meses: Decimal | None
    roi_12m: Decimal | None
    roi_24m: Decimal | None
    wacc_aa: Decimal
    vpl: Decimal
    tir_mensal: Decimal | None
    tir_anual: Decimal | None
    nopat_anual_aprox: Decimal
    eva_anual_aprox: Decimal
    necessidade_maxima_caixa: Decimal
    capital_suficiente: bool


@dataclass(frozen=True)
class ResultadoCalculo:
    wacc: WaccResultado
    fluxo_mensal: list[LinhaFluxoMensal]
    indicadores: Indicadores


# --------------------------------------------------------------------------
# 4.1 WACC
# --------------------------------------------------------------------------
def calcular_wacc(fontes: Sequence[FonteRecursoLike]) -> WaccResultado:
    total = sum((f.valor for f in fontes), ZERO)
    if total == ZERO:
        wacc_aa = ZERO
    else:
        soma_ponderada = sum((f.valor * f.custo_aa_pct for f in fontes), ZERO)
        wacc_aa = soma_ponderada / total
    wacc_mensal = (UM + wacc_aa) ** (UM / DOZE) - UM
    return WaccResultado(total_aportado=total, wacc_aa=wacc_aa, wacc_mensal=wacc_mensal)


# --------------------------------------------------------------------------
# Conversões e regras de ativação (seção 3.4 / 4.2)
# --------------------------------------------------------------------------
def receita_mensal_equivalente(receita: ReceitaLike, dias_uteis_mes: Decimal, semanas_mes: Decimal) -> Decimal:
    if receita.base == BASE_DIARIA:
        return receita.valor * dias_uteis_mes
    if receita.base == BASE_SEMANAL:
        return receita.valor * semanas_mes
    return receita.valor  # Mensal


def custo_mensal_membro(membro: MembroEquipeLike, encargos_pct: Decimal) -> Decimal:
    return membro.salario_bruto_mensal * (UM + encargos_pct) + membro.beneficios_mensais


def _ativo_no_mes(mes_inicio: int, recorrencia: str | None, mes_termino: int | None, m: int) -> bool:
    if mes_inicio > m:
        return False
    if recorrencia == RECORRENCIA_ATE_O_FIM:
        return True
    if recorrencia == RECORRENCIA_COM_TERMINO:
        return mes_termino is not None and mes_termino >= m
    return False


# --------------------------------------------------------------------------
# 4.2 Fluxo mensal
# --------------------------------------------------------------------------
def calcular_fluxo_mensal(
    parametro: ParametroLike,
    membros: Sequence[MembroEquipeLike],
    gastos: Sequence[GastoLike],
    receitas: Sequence[ReceitaLike],
    wacc_mensal: Decimal,
) -> list[LinhaFluxoMensal]:
    horizonte = parametro.horizonte_meses
    carga = parametro.carga_tributaria_pct
    encargos = parametro.encargos_pct
    dias_uteis = parametro.dias_uteis_mes
    semanas = parametro.semanas_mes

    linhas: list[LinhaFluxoMensal] = []
    fluxo_acumulado = ZERO
    acumulado_descontado = ZERO

    for m in range(1, horizonte + 1):
        receita_bruta = sum(
            (
                receita_mensal_equivalente(r, dias_uteis, semanas)
                for r in receitas
                if r.mes_inicio <= m
            ),
            ZERO,
        )
        impostos = receita_bruta * carga
        receita_liquida = receita_bruta - impostos

        custo_equipe = sum(
            (
                custo_mensal_membro(mb, encargos)
                for mb in membros
                if _ativo_no_mes(mb.mes_inicio, mb.recorrencia, mb.mes_termino, m)
            ),
            ZERO,
        )

        demais_gastos = sum(
            (
                g.valor
                for g in gastos
                if (g.tipo == TIPO_GASTO_UNICO and g.mes_inicio == m)
                or (
                    g.tipo == TIPO_GASTO_RECORRENTE
                    and _ativo_no_mes(g.mes_inicio, g.recorrencia, g.mes_termino, m)
                )
            ),
            ZERO,
        )

        total_saidas = impostos + custo_equipe + demais_gastos
        fluxo_liquido = receita_bruta - total_saidas
        fluxo_acumulado = fluxo_acumulado + fluxo_liquido
        fluxo_descontado = fluxo_liquido / ((UM + wacc_mensal) ** m)
        acumulado_descontado = acumulado_descontado + fluxo_descontado

        linhas.append(
            LinhaFluxoMensal(
                mes=m,
                receita_bruta=receita_bruta,
                impostos=impostos,
                receita_liquida=receita_liquida,
                custo_equipe=custo_equipe,
                demais_gastos=demais_gastos,
                total_saidas=total_saidas,
                fluxo_liquido=fluxo_liquido,
                fluxo_acumulado=fluxo_acumulado,
                fluxo_descontado=fluxo_descontado,
                acumulado_descontado=acumulado_descontado,
            )
        )

    return linhas


# --------------------------------------------------------------------------
# 4.3 Indicadores
# --------------------------------------------------------------------------
def _payback(acumulado: Sequence[Decimal], liquido: Sequence[Decimal], horizonte: int) -> Decimal | None:
    k = sum(1 for i in range(horizonte) if acumulado[i] < ZERO)
    if k == horizonte:
        return None
    if k == 0:
        return ZERO
    divisor = liquido[k]  # fluxo_liquido(k+1), 0-based index k
    if divisor <= ZERO:
        return None
    return Decimal(k) + abs(acumulado[k - 1]) / divisor


def _roi(acumulado: Sequence[Decimal], custos_mensais: Sequence[Decimal], n: int, horizonte: int) -> Decimal | None:
    if n > horizonte:
        return None
    denominador = sum(custos_mensais[:n], ZERO)
    if denominador == ZERO:
        return None
    return acumulado[n - 1] / denominador


def _tir(fluxos_liquidos: Sequence[Decimal]) -> tuple[Decimal | None, Decimal | None]:
    valores_float = [float(v) for v in fluxos_liquidos]
    try:
        tir_mensal_float = nf.irr(valores_float)
    except Exception:
        return None, None
    if tir_mensal_float is None or tir_mensal_float != tir_mensal_float:  # NaN check
        return None, None
    tir_mensal = Decimal(str(round(tir_mensal_float, 8)))
    tir_anual = (UM + tir_mensal) ** DOZE - UM
    return tir_mensal, tir_anual


def calcular_indicadores(
    parametro: ParametroLike,
    fontes: Sequence[FonteRecursoLike],
    fluxo: Sequence[LinhaFluxoMensal],
    wacc: WaccResultado,
) -> Indicadores:
    horizonte = parametro.horizonte_meses

    receita_bruta_total = sum((l.receita_bruta for l in fluxo), ZERO)
    impostos_totais = sum((l.impostos for l in fluxo), ZERO)
    custos_equipe_mensais = [l.custo_equipe for l in fluxo]
    demais_gastos_mensais = [l.demais_gastos for l in fluxo]
    custos_totais_mensais = [ce + dg for ce, dg in zip(custos_equipe_mensais, demais_gastos_mensais)]
    investimento_total = sum(custos_totais_mensais, ZERO)

    acumulado = [l.fluxo_acumulado for l in fluxo]
    liquido = [l.fluxo_liquido for l in fluxo]
    acumulado_descontado = [l.acumulado_descontado for l in fluxo]
    descontado = [l.fluxo_descontado for l in fluxo]

    resultado_acumulado = acumulado[-1] if acumulado else ZERO

    payback_simples = _payback(acumulado, liquido, horizonte)
    payback_descontado = _payback(acumulado_descontado, descontado, horizonte)

    roi_12m = _roi(acumulado, custos_totais_mensais, 12, horizonte)
    roi_24m = _roi(acumulado, custos_totais_mensais, 24, horizonte)

    vpl = sum(descontado, ZERO)
    tir_mensal, tir_anual = _tir(liquido)

    nopat_anual_aprox = resultado_acumulado / (Decimal(horizonte) / DOZE)
    encargo_capital = wacc.total_aportado * wacc.wacc_aa
    eva_anual_aprox = nopat_anual_aprox - encargo_capital

    necessidade_maxima_caixa = max(ZERO, -min(acumulado)) if acumulado else ZERO
    capital_suficiente = necessidade_maxima_caixa <= sum((f.valor for f in fontes), ZERO)

    return Indicadores(
        investimento_total=investimento_total,
        receita_bruta_total=receita_bruta_total,
        impostos_totais=impostos_totais,
        resultado_acumulado=resultado_acumulado,
        payback_simples_meses=payback_simples,
        payback_descontado_meses=payback_descontado,
        roi_12m=roi_12m,
        roi_24m=roi_24m,
        wacc_aa=wacc.wacc_aa,
        vpl=vpl,
        tir_mensal=tir_mensal,
        tir_anual=tir_anual,
        nopat_anual_aprox=nopat_anual_aprox,
        eva_anual_aprox=eva_anual_aprox,
        necessidade_maxima_caixa=necessidade_maxima_caixa,
        capital_suficiente=capital_suficiente,
    )


# --------------------------------------------------------------------------
# Mensagem obrigatória de EVA aproximado (seção 4.4) — reutilizada por
# templates de tela, Resumo Executivo e PDF; nunca reescrever o texto em
# outro lugar.
# --------------------------------------------------------------------------
AVISO_EVA_APROXIMADO = (
    "⚠ EVA APROXIMADO — cálculo gerencial simplificado. O NOPAT foi aproximado pela "
    "média anual do fluxo operacional do projeto (já líquido da carga tributária informada), "
    "sem DRE completa (depreciação, IRPJ/CSLL efetivos, ajustes contábeis). Apoia a decisão de "
    "investimento; NÃO substitui apuração contábil formal. Valide com o contador."
)


# --------------------------------------------------------------------------
# Ponto de entrada único
# --------------------------------------------------------------------------
def calcular_projeto(
    parametro: ParametroLike,
    fontes: Sequence[FonteRecursoLike],
    membros: Sequence[MembroEquipeLike],
    gastos: Sequence[GastoLike],
    receitas: Sequence[ReceitaLike],
) -> ResultadoCalculo:
    wacc = calcular_wacc(fontes)
    fluxo = calcular_fluxo_mensal(parametro, membros, gastos, receitas, wacc.wacc_mensal)
    indicadores = calcular_indicadores(parametro, fontes, fluxo, wacc)
    return ResultadoCalculo(wacc=wacc, fluxo_mensal=fluxo, indicadores=indicadores)
