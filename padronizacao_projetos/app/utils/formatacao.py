"""Formatação numérica pt-BR centralizada (seção 7). Nenhum template ou
serviço deve formatar número por conta própria — sempre importar daqui.

Regra geral: decimal com vírgula, milhar com ponto.
    Moeda:      R$ 1.234.567,89
    Percentual: 8,50%
    Meses:      7,5 meses

Não usar `locale.setlocale` (dependente do SO) — `babel` é independente de
locale do sistema operacional (seção 7.2).
"""
from decimal import Decimal, InvalidOperation

from babel.numbers import format_currency as _babel_format_currency
from babel.numbers import format_decimal as _babel_format_decimal
from babel.numbers import format_percent as _babel_format_percent

LOCALE = "pt_BR"

# babel usa NBSP (U+00A0) entre "R$" e o valor — trocamos por espaço comum
# para evitar caracteres invisíveis inesperados em templates/PDF.
_NBSP = "\xa0"


def format_moeda(valor: Decimal | float | int | None) -> str:
    if valor is None:
        return "—"
    texto = _babel_format_currency(valor, "BRL", locale=LOCALE)
    return texto.replace(_NBSP, " ")


def format_percentual(fracao: Decimal | float | int | None, casas: int = 2) -> str:
    """Recebe a FRAÇÃO (0,085 = 8,50%), nunca o valor já multiplicado por 100."""
    if fracao is None:
        return "—"
    padrao = "#,##0." + ("0" * casas) + "%"
    return _babel_format_percent(fracao, format=padrao, locale=LOCALE)


def format_decimal(valor: Decimal | float | int | None, casas: int = 2) -> str:
    if valor is None:
        return "—"
    padrao = "#,##0." + ("0" * casas) if casas else "#,##0"
    return _babel_format_decimal(valor, format=padrao, locale=LOCALE)


def format_meses(valor: Decimal | float | int | None) -> str:
    if valor is None:
        return "Não atinge no horizonte"
    texto = format_decimal(valor, casas=1)
    unidade = "mês" if valor == Decimal("1.0") else "meses"
    return f"{texto} {unidade}"


def parse_decimal_pt_br(texto: str) -> Decimal:
    """Parser de entrada pt-BR (seção 7.3): aceita vírgula como separador
    decimal e ponto como separador de milhar na digitação; retorna Decimal
    com ponto (padrão SQL) para persistência."""
    if texto is None:
        raise InvalidOperation("valor vazio")
    limpo = texto.strip()
    if not limpo:
        raise InvalidOperation("valor vazio")
    limpo = limpo.replace("R$", "").replace("%", "").strip()
    limpo = limpo.replace(".", "").replace(",", ".")
    return Decimal(limpo)


def parse_percentual_pt_br(texto: str) -> Decimal:
    """Entrada em % na tela (ex.: '8,50'), armazenada como fração (0,0850) —
    seção 5."""
    return parse_decimal_pt_br(texto) / Decimal("100")
