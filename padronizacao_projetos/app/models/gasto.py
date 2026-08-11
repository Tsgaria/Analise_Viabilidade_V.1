from decimal import Decimal

from sqlalchemy import CheckConstraint, ForeignKey, Integer, Numeric, String
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db import Base

TIPO_GASTO_VALORES = ("Único", "Recorrente")
RECORRENCIA_VALORES = ("Até o fim do horizonte", "Com data de término")


class Gasto(Base):
    """1:N — demais gastos (seção 3.4).

    `categoria` é texto livre definido pelo usuário (v1.2) — normalizar com
    trim na camada de serviço; agrupamentos em relatórios são
    case-insensitive (`SELECT categoria, SUM(valor) ... GROUP BY` — seção 8,
    item 2). A tela pode oferecer autocomplete com
    `SELECT DISTINCT categoria`, nunca como restrição."""

    __tablename__ = "gasto"
    __table_args__ = (
        CheckConstraint(f"tipo IN {TIPO_GASTO_VALORES}", name="ck_gasto_tipo"),
        CheckConstraint(
            f"recorrencia IS NULL OR recorrencia IN {RECORRENCIA_VALORES}", name="ck_gasto_recorrencia"
        ),
        CheckConstraint("valor >= 0", name="ck_gasto_valor_nao_negativo"),
        CheckConstraint(
            "(tipo = 'Único' AND recorrencia IS NULL AND mes_termino IS NULL)"
            " OR (tipo = 'Recorrente' AND recorrencia = 'Até o fim do horizonte' AND mes_termino IS NULL)"
            " OR (tipo = 'Recorrente' AND recorrencia = 'Com data de término'"
            "     AND mes_termino IS NOT NULL AND mes_termino >= mes_inicio)",
            name="ck_gasto_tipo_recorrencia_coerente",
        ),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    projeto_id: Mapped[int] = mapped_column(
        ForeignKey("projeto.id", ondelete="CASCADE"), index=True, nullable=False
    )
    descricao: Mapped[str] = mapped_column(String(150), nullable=False)
    categoria: Mapped[str | None] = mapped_column(String(60), nullable=True)
    valor: Mapped[Decimal] = mapped_column(Numeric(15, 2), nullable=False)
    tipo: Mapped[str] = mapped_column(String(15), nullable=False)
    mes_inicio: Mapped[int] = mapped_column(Integer, nullable=False)
    recorrencia: Mapped[str | None] = mapped_column(String(30), nullable=True)
    mes_termino: Mapped[int | None] = mapped_column(Integer, nullable=True)

    projeto: Mapped["Projeto"] = relationship(back_populates="gastos")
