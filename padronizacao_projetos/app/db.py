"""Camada de acesso a dados: engine/sessão SQLAlchemy, agnóstica de banco
(SQLite ou PostgreSQL — seção 2 da especificação)."""
from sqlalchemy import create_engine
from sqlalchemy.orm import DeclarativeBase, scoped_session, sessionmaker


class Base(DeclarativeBase):
    pass


engine = None
SessionLocal: scoped_session | None = None


def init_engine(config):
    global engine, SessionLocal
    engine = create_engine(config.SQLALCHEMY_DATABASE_URI, **config.SQLALCHEMY_ENGINE_OPTIONS)
    SessionLocal = scoped_session(sessionmaker(bind=engine, autoflush=False, autocommit=False, expire_on_commit=False))
    return engine


def get_session():
    if SessionLocal is None:
        raise RuntimeError("init_engine() precisa ser chamado antes de get_session()")
    return SessionLocal()
