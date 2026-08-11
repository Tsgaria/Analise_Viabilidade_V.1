"""Lista única de abas (seção 6.4, observação final): a navegação é gerada
dinamicamente a partir daqui — incluir/reordenar abas não exige tocar em
template de layout algum, só esta lista."""

ABAS = [
    {"slug": "capa", "numero": 1, "titulo": "Capa/Identificação", "endpoint": "projetos.capa"},
    {"slug": "premissas", "numero": 2, "titulo": "Premissas", "endpoint": "projetos.premissas"},
    {"slug": "entrada-dados", "numero": 3, "titulo": "Entrada de Dados", "endpoint": "projetos.entrada_dados"},
    {"slug": "gastos", "numero": 4, "titulo": "Gastos", "endpoint": "projetos.gastos"},
    {"slug": "receitas", "numero": 5, "titulo": "Receitas", "endpoint": "projetos.receitas"},
    {"slug": "fluxo-caixa", "numero": 6, "titulo": "Fluxo de Caixa", "endpoint": "projetos.fluxo_caixa"},
    {"slug": "indicadores", "numero": 7, "titulo": "Indicadores + Resumo Executivo", "endpoint": "projetos.indicadores"},
]


def aba_por_slug(slug: str) -> dict | None:
    for aba in ABAS:
        if aba["slug"] == slug:
            return aba
    return None
