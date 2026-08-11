from decimal import Decimal

from sqlalchemy import CheckConstraint, ForeignKey, Integer, Numeric, String
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db import Base

RECORRENCIA_VALORES = ("Até o fim do horizonte", "Com data de término")


class MembroEquipe(Base):
    """1:N (seção 3.4).

    Custo mensal calculado (nunca gravado):
    `salario_bruto_mensal × (1 + encargos_pct) + beneficios_mensais`
    — ver `app.services.calculo_financeiro.custo_mensal_membro`."""

    __tablename__ = "membro_equipe"
    __table_args__ = (
        CheckConstraint(f"recorrencia IN {RECORRENCIA_VALORES}", name="ck_membro_equipe_recorrencia"),
        CheckConstraint("salario_bruto_mensal >= 0", name="ck_membro_equipe_salario_nao_negativo"),
        CheckConstraint("beneficios_mensais >= 0", name="ck_membro_equipe_beneficios_nao_negativo"),
        CheckConstraint(
            "(recorrencia = 'Com data de término' AND mes_termino IS NOT NULL AND mes_termino >= mes_inicio)"
            " OR (recorrencia = 'Até o fim do horizonte' AND mes_termino IS NULL)",
            name="ck_membro_equipe_mes_termino_coerente",
        ),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    projeto_id: Mapped[int] = mapped_column(
        ForeignKey("projeto.id", ondelete="CASCADE"), index=True, nullable=False
    )
    cargo_funcao: Mapped[str | None] = mapped_column(String(100), nullable=True)
    salario_bruto_mensal: Mapped[Decimal] = mapped_column(Numeric(15, 2), nullable=False)
    beneficios_mensais: Mapped[Decimal] = mapped_column(Numeric(15, 2), default=Decimal("0"), nullable=False)
    mes_inicio: Mapped[int] = mapped_column(Integer, nullable=False)
    recorrencia: Mapped[str] = mapped_column(String(30), nullable=False)
    mes_termino: Mapped[int | None] = mapped_column(Integer, nullable=True)

    projeto: Mapped["Projeto"] = relationship(back_populates="membros_equipe")
