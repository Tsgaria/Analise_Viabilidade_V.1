"""Validações de entrada (seção 5). Retornam mensagem de erro (str) ou None
quando válido — a camada de rotas decide o que fazer com o erro (re-render
do formulário com a mensagem, nunca um 500)."""
from decimal import Decimal

RECORRENCIA_COM_TERMINO = "Com data de término"


def validar_valor_monetario(valor: Decimal) -> str | None:
    if valor is None or valor < 0:
        return "Informe um valor maior ou igual a zero"
    return None


def validar_mes_inicio(mes: int, horizonte: int) -> str | None:
    if mes is None or not (1 <= mes <= horizonte):
        return f"Mês de início deve estar entre 1 e {horizonte}"
    return None


def validar_recorrencia_termino(recorrencia: str | None, mes_inicio: int, mes_termino: int | None) -> str | None:
    if recorrencia == RECORRENCIA_COM_TERMINO:
        if mes_termino is None:
            return "Informe o mês de término"
        if mes_termino < mes_inicio:
            return "Mês de término não pode ser anterior ao início"
    return None


def validar_carga_tributaria(fracao: Decimal) -> str | None:
    if fracao is None or not (0 <= fracao <= 1):
        return "Informe o percentual entre 0% e 100%"
    return None


def alerta_projeto_sem_receita(receitas: list) -> str | None:
    if not receitas:
        return "Projeto sem receita estimada — indicadores de retorno ficarão indisponíveis"
    return None


def alerta_caixa_insuficiente(necessidade_maxima_caixa: Decimal, total_aportado: Decimal) -> str | None:
    if necessidade_maxima_caixa > total_aportado:
        return "Capital aportado insuficiente para a necessidade de caixa"
    return None
