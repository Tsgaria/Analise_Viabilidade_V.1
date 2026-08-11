from sqlalchemy import String
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db import Base


class EmpresaConfig(Base):
    """Registro único hoje; isolada para permitir multiempresa no futuro
    (seção 8, item 4) bastando adicionar seletor de empresa."""

    __tablename__ = "empresa_config"

    id: Mapped[int] = mapped_column(primary_key=True)
    razao_social: Mapped[str] = mapped_column(String(120), nullable=False)

    # Variante de fundo branco (padrão) — seção 6.2
    logo_path: Mapped[str | None] = mapped_column(String(255), nullable=True)

    # (v1.3) Variante de fundo preto — obrigatória em telas/cabeçalhos de fundo preto
    logo_path_fundo_escuro: Mapped[str | None] = mapped_column(String(255), nullable=True)

    cor_primaria_hex: Mapped[str] = mapped_column(String(7), default="#F5B219", nullable=False)
    rodape_impressao: Mapped[str] = mapped_column(
        String(200),
        default="Desenvolvido por: Macrogestão Consultoria e Ensino Ltda",
        nullable=False,
    )

    projetos: Mapped[list["Projeto"]] = relationship(back_populates="empresa")

    def __repr__(self) -> str:
        return f"<EmpresaConfig {self.razao_social}>"
