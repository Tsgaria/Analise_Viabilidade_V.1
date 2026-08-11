from decimal import Decimal

from sqlalchemy import CheckConstraint, ForeignKey, Numeric, String
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db import Base

TIPO_FONTE_VALORES = ("Próprio", "Terceiros")


class FonteRecurso(Base):
    """1:N — aportes (seção 3.4). JAMAIS entram no fluxo operacional como
    receita (seção 4.5) — servem só para suficiência de caixa e WACC/EVA."""

    __tablename__ = "fonte_recurso"
    __table_args__ = (
        CheckConstraint(f"tipo IN {TIPO_FONTE_VALORES}", name="ck_fonte_recurso_tipo"),
        CheckConstraint("valor >= 0", name="ck_fonte_recurso_valor_nao_negativo"),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    projeto_id: Mapped[int] = mapped_column(
        ForeignKey("projeto.id", ondelete="CASCADE"), index=True, nullable=False
    )
    tipo: Mapped[str] = mapped_column(String(20), nullable=False)
    descricao: Mapped[str | None] = mapped_column(String(120), nullable=True)
    valor: Mapped[Decimal] = mapped_column(Numeric(15, 2), nullable=False)
    custo_aa_pct: Mapped[Decimal] = mapped_column(Numeric(7, 4), nullable=False)

    projeto: Mapped["Projeto"] = relationship(back_populates="fontes_recurso")
