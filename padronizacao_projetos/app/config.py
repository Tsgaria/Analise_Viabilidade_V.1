import os

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


class Config:
    """Configuração agnóstica de banco — SQLite por padrão (mono-usuário),
    PostgreSQL via DATABASE_URL (multiusuário). O código de modelos/serviços
    usa apenas recursos suportados por ambos (seção 2 da especificação)."""

    SECRET_KEY = os.environ.get("SECRET_KEY", "dev-somente-para-desenvolvimento-local")
    SQLALCHEMY_DATABASE_URI = os.environ.get(
        "DATABASE_URL", f"sqlite:///{os.path.join(BASE_DIR, 'padronizacao_projetos.db')}"
    )
    SQLALCHEMY_ENGINE_OPTIONS = {}
    if SQLALCHEMY_DATABASE_URI.startswith("sqlite"):
        SQLALCHEMY_ENGINE_OPTIONS["connect_args"] = {"check_same_thread": False}

    JSON_AS_ASCII = False
