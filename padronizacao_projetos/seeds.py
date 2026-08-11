"""Dados de domínio iniciais (seção 9 da especificação).

Uso:
    python seeds.py

Idempotente: pode ser rodado várias vezes sem duplicar registros (usa
`nome`/`razao_social` como chave de verificação).
"""
from app.config import Config
from app.db import init_engine, get_session
import app.models  # noqa: F401 — registra os modelos em Base.metadata
from app.models import EmpresaConfig, RegimeTributario

REGIMES = [
    dict(
        nome="Simples Nacional",
        observacao_fiscal=(
            "Alíquota efetiva varia por faixa de receita bruta acumulada nos últimos 12 meses "
            "(Anexos I a V da LC 123/2006). Confirme a faixa e o anexo vigentes com o contador "
            "antes de lançar a carga tributária do projeto."
        ),
    ),
    dict(
        nome="Lucro Presumido",
        observacao_fiscal=(
            "Carga tributária combina IRPJ, CSLL, PIS e COFINS sobre presunção de lucro (percentual "
            "varia por atividade) mais ISS/ICMS conforme o município/estado. Não há a mesma "
            "progressividade do Simples — valide a alíquota efetiva com o contador."
        ),
    ),
    dict(
        nome="Lucro Real",
        observacao_fiscal=(
            "IRPJ e CSLL incidem sobre o lucro contábil efetivamente apurado (não sobre a receita "
            "bruta) — a carga tributária informada aqui é uma simplificação gerencial para fins de "
            "projeção de caixa e não substitui a apuração real do regime."
        ),
    ),
]


def seed_regimes_tributarios(session) -> None:
    existentes = {r.nome for r in session.query(RegimeTributario).all()}
    for regime in REGIMES:
        if regime["nome"] not in existentes:
            session.add(RegimeTributario(**regime, ativo=True))
    session.commit()


def seed_empresa_config(session) -> None:
    if session.query(EmpresaConfig).count() > 0:
        return
    session.add(
        EmpresaConfig(
            razao_social="Macrogestão Consultoria e Ensino Ltda",
            logo_path="img/logo_macrogestao_fundo_branco.png",
            logo_path_fundo_escuro="img/logo_macrogestao_fundo_preto.png",
            cor_primaria_hex="#F5B219",
            rodape_impressao="Desenvolvido por: Macrogestão Consultoria e Ensino Ltda",
        )
    )
    session.commit()


def main() -> None:
    init_engine(Config)
    session = get_session()
    try:
        seed_regimes_tributarios(session)
        seed_empresa_config(session)
        print("Seeds aplicados com sucesso.")
    finally:
        session.close()


if __name__ == "__main__":
    main()
