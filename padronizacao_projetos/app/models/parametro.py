from decimal import Decimal

from sqlalchemy import ForeignKey, Integer, Numeric
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db import Base


class ParametroProjeto(Base):
    """1:1 — parâmetros de cálculo, versionáveis por projeto (seção 3.3).

    `horizonte_meses` é sempre lido dinamicamente pelos serviços de cálculo —
    nenhum loop pode assumir 24 fixo (seção 8, item 1)."""

    __tablename__ = "parametro_projeto"

    id: Mapped[int] = mapped_column(primary_key=True)
    projeto_id: Mapped[int] = mapped_column(
        ForeignKey("projeto.id", ondelete="CASCADE"), unique=True, nullable=False
    )
    regime_tributario_id: Mapped[int] = mapped_column(
        ForeignKey("regime_tributario.id"), nullable=False
    )
    carga_tributaria_pct: Mapped[Decimal] = mapped_column(Numeric(7, 4), nullable=False)
    encargos_pct: Mapped[Decimal] = mapped_column(Numeric(7, 4), nullable=False)
    dias_uteis_mes: Mapped[Decimal] = mapped_column(Numeric(5, 2), default=Decimal("22.00"), nullable=False)
    semanas_mes: Mapped[Decimal] = mapped_column(Numeric(5, 2), default=Decimal("4.33"), nullable=False)
    horizonte_meses: Mapped[int] = mapped_column(Integer, default=24, nullable=False)

    projeto: Mapped["Projeto"] = relationship(back_populates="parametro")
    regime_tributario: Mapped["RegimeTributario"] = relationship()
