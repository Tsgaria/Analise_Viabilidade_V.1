from decimal import Decimal

from sqlalchemy import CheckConstraint, ForeignKey, Integer, Numeric, String
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db import Base

BASE_VALORES = ("Diário", "Semanal", "Mensal")


class Receita(Base):
    """1:N — faturamento do projeto (seção 3.4).

    Conversão para base mensal é sempre calculada, nunca gravada — ver
    `app.services.calculo_financeiro.receita_mensal_equivalente`."""

    __tablename__ = "receita"
    __table_args__ = (
        CheckConstraint(f"base IN {BASE_VALORES}", name="ck_receita_base"),
        CheckConstraint("valor >= 0", name="ck_receita_valor_nao_negativo"),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    projeto_id: Mapped[int] = mapped_column(
        ForeignKey("projeto.id", ondelete="CASCADE"), index=True, nullable=False
    )
    descricao: Mapped[str] = mapped_column(String(150), nullable=False)
    valor: Mapped[Decimal] = mapped_column(Numeric(15, 2), nullable=False)
    base: Mapped[str] = mapped_column(String(10), nullable=False)
    mes_inicio: Mapped[int] = mapped_column(Integer, nullable=False)

    projeto: Mapped["Projeto"] = relationship(back_populates="receitas")
