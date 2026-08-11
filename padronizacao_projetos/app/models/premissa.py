from sqlalchemy import ForeignKey, Integer, Numeric, String, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db import Base


class Premissa(Base):
    """1:1 com projeto (seção 3.3)."""

    __tablename__ = "premissa"

    id: Mapped[int] = mapped_column(primary_key=True)
    projeto_id: Mapped[int] = mapped_column(
        ForeignKey("projeto.id", ondelete="CASCADE"), unique=True, nullable=False
    )
    justificativa: Mapped[str | None] = mapped_column(Text, nullable=True)
    melhorias_esperadas: Mapped[str | None] = mapped_column(Text, nullable=True)
    resultado_qualitativo: Mapped[str | None] = mapped_column(Text, nullable=True)

    projeto: Mapped["Projeto"] = relationship(back_populates="premissa")


class MetaQuantitativa(Base):
    """1:N — metas quantitativas do projeto (seção 3.3)."""

    __tablename__ = "meta_quantitativa"

    id: Mapped[int] = mapped_column(primary_key=True)
    projeto_id: Mapped[int] = mapped_column(
        ForeignKey("projeto.id", ondelete="CASCADE"), index=True, nullable=False
    )
    indicador: Mapped[str] = mapped_column(String(120), nullable=False)
    valor_alvo: Mapped[float] = mapped_column(Numeric(15, 2), nullable=True)
    unidade: Mapped[str | None] = mapped_column(String(30), nullable=True)
    prazo_meses: Mapped[int | None] = mapped_column(Integer, nullable=True)

    projeto: Mapped["Projeto"] = relationship(back_populates="metas")
