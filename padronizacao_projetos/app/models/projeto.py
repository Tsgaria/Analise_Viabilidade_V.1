from datetime import date, datetime

from sqlalchemy import CheckConstraint, Date, DateTime, ForeignKey, String, func
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db import Base

STATUS_VALORES = ("Rascunho", "Em análise", "Aprovado", "Reprovado")


class Projeto(Base):
    __tablename__ = "projeto"
    __table_args__ = (
        CheckConstraint(f"status IN {STATUS_VALORES}", name="ck_projeto_status"),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    empresa_id: Mapped[int] = mapped_column(ForeignKey("empresa_config.id"), nullable=False)
    nome: Mapped[str] = mapped_column(String(150), nullable=False)
    responsavel: Mapped[str | None] = mapped_column(String(100), nullable=True)
    area_departamento: Mapped[str | None] = mapped_column(String(100), nullable=True)
    data_elaboracao: Mapped[date | None] = mapped_column(Date, nullable=True)
    versao_documento: Mapped[str | None] = mapped_column(String(20), nullable=True)
    status: Mapped[str] = mapped_column(String(20), default="Rascunho", nullable=False)
    criado_em: Mapped[datetime] = mapped_column(DateTime, server_default=func.now(), nullable=False)
    atualizado_em: Mapped[datetime] = mapped_column(
        DateTime, server_default=func.now(), onupdate=func.now(), nullable=False
    )

    empresa: Mapped["EmpresaConfig"] = relationship(back_populates="projetos")

    premissa: Mapped["Premissa | None"] = relationship(
        back_populates="projeto", cascade="all, delete-orphan", uselist=False
    )
    parametro: Mapped["ParametroProjeto | None"] = relationship(
        back_populates="projeto", cascade="all, delete-orphan", uselist=False
    )
    metas: Mapped[list["MetaQuantitativa"]] = relationship(
        back_populates="projeto", cascade="all, delete-orphan"
    )
    fontes_recurso: Mapped[list["FonteRecurso"]] = relationship(
        back_populates="projeto", cascade="all, delete-orphan"
    )
    membros_equipe: Mapped[list["MembroEquipe"]] = relationship(
        back_populates="projeto", cascade="all, delete-orphan"
    )
    gastos: Mapped[list["Gasto"]] = relationship(back_populates="projeto", cascade="all, delete-orphan")
    receitas: Mapped[list["Receita"]] = relationship(back_populates="projeto", cascade="all, delete-orphan")
    snapshots: Mapped[list["SnapshotIndicadores"]] = relationship(back_populates="projeto")
    aprovacoes: Mapped[list["Aprovacao"]] = relationship(back_populates="projeto")

    def __repr__(self) -> str:
        return f"<Projeto {self.nome!r} status={self.status}>"
