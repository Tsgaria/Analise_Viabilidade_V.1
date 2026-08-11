"""Agrega todos os modelos para que Base.metadata e Alembic os enxerguem
com um único import (`import app.models`)."""
from app.db import Base
from app.models.dominio import RegimeTributario
from app.models.empresa import EmpresaConfig
from app.models.projeto import Projeto
from app.models.premissa import Premissa, MetaQuantitativa
from app.models.parametro import ParametroProjeto
from app.models.recurso import FonteRecurso
from app.models.equipe import MembroEquipe
from app.models.gasto import Gasto
from app.models.receita import Receita
from app.models.resultado import SnapshotIndicadores, FluxoMensal, Aprovacao

__all__ = [
    "Base",
    "RegimeTributario",
    "EmpresaConfig",
    "Projeto",
    "Premissa",
    "MetaQuantitativa",
    "ParametroProjeto",
    "FonteRecurso",
    "MembroEquipe",
    "Gasto",
    "Receita",
    "SnapshotIndicadores",
    "FluxoMensal",
    "Aprovacao",
]
