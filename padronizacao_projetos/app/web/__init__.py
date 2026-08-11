from flask import Flask

from app.config import Config
from app.db import init_engine, get_session
import app.models  # noqa: F401 — registra os modelos em Base.metadata
from app.utils import formatacao


def create_app(config_class=Config) -> Flask:
    app = Flask(__name__)
    app.config.from_object(config_class)

    init_engine(config_class)

    @app.teardown_appcontext
    def remove_session(exception=None):
        from app.db import SessionLocal
        if SessionLocal is not None:
            SessionLocal.remove()

    # Formatação pt-BR disponível em qualquer template (seção 7) — nenhum
    # template formata número por conta própria.
    app.jinja_env.filters["moeda"] = formatacao.format_moeda
    app.jinja_env.filters["percentual"] = formatacao.format_percentual
    app.jinja_env.filters["decimal"] = formatacao.format_decimal
    app.jinja_env.filters["meses"] = formatacao.format_meses

    from app.web.routes import bp as projetos_bp
    app.register_blueprint(projetos_bp)

    return app
