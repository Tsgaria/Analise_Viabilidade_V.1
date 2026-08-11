from datetime import date, datetime
from decimal import Decimal

from sqlalchemy import (
    Boolean,
    CheckConstraint,
    Date,
    DateTime,
    ForeignKey,
    Integer,
    Numeric,
    String,
    Text,
    UniqueConstraint,
    func,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db import Base

DECISAO_VALORES = ("Aprovado", "Reprovado", "Revisar")


class SnapshotIndicadores(Base):
    """Congelamento dos indicadores calculados, para auditoria e histórico de
    decisão (seção 3.5). `ON DELETE RESTRICT` a partir de projeto — histórico
    não se apaga em cascata (seção 3.6)."""

    __tablename__ = "snapshot_indicadores"

    id: Mapped[int] = mapped_column(primary_key=True)
    projeto_id: Mapped[int] = mapped_column(
        ForeignKey("projeto.id", ondelete="RESTRICT"), index=True, nullable=False
    )
    gerado_em: Mapped[datetime] = mapped_column(DateTime, server_default=func.now(), nullable=False)

    investimento_total: Mapped[Decimal] = mapped_column(Numeric(15, 2), nullable=False)
    receita_bruta_total: Mapped[Decimal] = mapped_column(Numeric(15, 2), nullable=False)
    impostos_totais: Mapped[Decimal] = mapped_column(Numeric(15, 2), nullable=False)
    resultado_acumulado: Mapped[Decimal] = mapped_column(Numeric(15, 2), nullable=False)

    payback_simples_meses: Mapped[Decimal | None] = mapped_column(Numeric(6, 2), nullable=True)
    payback_descontado_meses: Mapped[Decimal | None] = mapped_column(Numeric(6, 2), nullable=True)

    roi_12m: Mapped[Decimal | None] = mapped_column(Numeric(9, 4), nullable=True)
    roi_24m: Mapped[Decimal | None] = mapped_column(Numeric(9, 4), nullable=True)

    wacc_aa: Mapped[Decimal] = mapped_column(Numeric(7, 4), nullable=False)
    vpl: Mapped[Decimal] = mapped_column(Numeric(15, 2), nullable=False)
    tir_mensal: Mapped[Decimal | None] = mapped_column(Numeric(9, 4), nullable=True)
    tir_anual: Mapped[Decimal | None] = mapped_column(Numeric(9, 4), nullable=True)

    nopat_anual_aprox: Mapped[Decimal] = mapped_column(Numeric(15, 2), nullable=False)
    eva_anual_aprox: Mapped[Decimal] = mapped_column(Numeric(15, 2), nullable=False)

    necessidade_maxima_caixa: Mapped[Decimal] = mapped_column(Numeric(15, 2), nullable=False)
    capital_suficiente: Mapped[bool] = mapped_column(Boolean, nullable=False)

    projeto: Mapped["Projeto"] = relationship(back_populates="snapshots")
    fluxos_mensais: Mapped[list["FluxoMensal"]] = relationship(
        back_populates="snapshot", cascade="all, delete-orphan", order_by="FluxoMensal.mes"
    )
    aprovacoes: Mapped[list["Aprovacao"]] = relationship(back_populates="snapshot")


class FluxoMensal(Base):
    """Detalhe do snapshot, 1 linha por mês (seção 3.5)."""

    __tablename__ = "fluxo_mensal"
    __table_args__ = (UniqueConstraint("snapshot_id", "mes", name="uq_fluxo_mensal_snapshot_mes"),)

    id: Mapped[int] = mapped_column(primary_key=True)
    snapshot_id: Mapped[int] = mapped_column(
        ForeignKey("snapshot_indicadores.id", ondelete="CASCADE"), index=True, nullable=False
    )
    mes: Mapped[int] = mapped_column(Integer, nullable=False)

    receita_bruta: Mapped[Decimal] = mapped_column(Numeric(15, 2), nullable=False)
    impostos: Mapped[Decimal] = mapped_column(Numeric(15, 2), nullable=False)
    receita_liquida: Mapped[Decimal] = mapped_column(Numeric(15, 2), nullable=False)
    custo_equipe: Mapped[Decimal] = mapped_column(Numeric(15, 2), nullable=False)
    demais_gastos: Mapped[Decimal] = mapped_column(Numeric(15, 2), nullable=False)
    total_saidas: Mapped[Decimal] = mapped_column(Numeric(15, 2), nullable=False)
    fluxo_liquido: Mapped[Decimal] = mapped_column(Numeric(15, 2), nullable=False)
    fluxo_acumulado: Mapped[Decimal] = mapped_column(Numeric(15, 2), nullable=False)
    fluxo_descontado: Mapped[Decimal] = mapped_column(Numeric(15, 2), nullable=False)
    acumulado_descontado: Mapped[Decimal] = mapped_column(Numeric(15, 2), nullable=False)

    snapshot: Mapped["SnapshotIndicadores"] = relationship(back_populates="fluxos_mensais")


class Aprovacao(Base):
    """Decisão sobre o projeto, referenciando números congelados de um
    snapshot (seção 3.5)."""

    __tablename__ = "aprovacao"
    __table_args__ = (CheckConstraint(f"decisao IN {DECISAO_VALORES}", name="ck_aprovacao_decisao"),)

    id: Mapped[int] = mapped_column(primary_key=True)
    projeto_id: Mapped[int] = mapped_column(
        ForeignKey("projeto.id", ondelete="RESTRICT"), index=True, nullable=False
    )
    snapshot_id: Mapped[int] = mapped_column(
        ForeignKey("snapshot_indicadores.id", ondelete="RESTRICT"), nullable=False
    )
    decisao: Mapped[str] = mapped_column(String(15), nullable=False)
    aprovado_por: Mapped[str | None] = mapped_column(String(100), nullable=True)
    data_decisao: Mapped[date | None] = mapped_column(Date, nullable=True)
    observacoes: Mapped[str | None] = mapped_column(Text, nullable=True)

    projeto: Mapped["Projeto"] = relationship(back_populates="aprovacoes")
    snapshot: Mapped["SnapshotIndicadores"] = relationship(back_populates="aprovacoes")
