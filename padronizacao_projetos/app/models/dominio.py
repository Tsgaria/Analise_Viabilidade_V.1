from sqlalchemy import Boolean, String, Text
from sqlalchemy.orm import Mapped, mapped_column

from app.db import Base


class RegimeTributario(Base):
    """Tabela de domínio (lookup) — extensível sem alterar código (seção 3.2).
    Nunca fazer DELETE: desativar via `ativo = False` (seção 8, item 7)."""

    __tablename__ = "regime_tributario"

    id: Mapped[int] = mapped_column(primary_key=True)
    nome: Mapped[str] = mapped_column(String(60), unique=True, nullable=False)
    observacao_fiscal: Mapped[str | None] = mapped_column(Text, nullable=True)
    ativo: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)

    def __repr__(self) -> str:
        return f"<RegimeTributario {self.nome}>"
