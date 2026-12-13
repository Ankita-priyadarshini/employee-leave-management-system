from flask import Flask, jsonify

from common.logging_config import configure_logging

from .config import Config
from .extensions import db, migrate, jwt, cache


def create_app(test_config=None):
    app = Flask(__name__)

    app.config.from_object(Config)

    if test_config is not None:
        app.config.update(test_config)

    for key in ("SECRET_KEY", "JWT_SECRET_KEY"):
        value = app.config.get(key)

        if (
            not isinstance(value, str)
            or len(value) < 32
            or value.startswith("replace-with")
        ):
            raise RuntimeError(
                f"{key} must contain a secure secret key."
            )

    configure_logging(app, "api")

    db.init_app(app)
    migrate.init_app(app, db)
    jwt.init_app(app)
    cache.init_app(app)

    from . import models
    from .commands import register_commands
    from .routes.auth import auth_bp
    from .routes.leaves import leaves_bp
    from .utils.errors import register_error_handlers

    register_commands(app)
    register_error_handlers(app)

    app.register_blueprint(auth_bp)
    app.register_blueprint(leaves_bp)

    @app.get("/api/health")
    def health_check():
        return jsonify({
            "status": "ok",
            "service": "employee-leave-api"
        }), 200

    @app.after_request
    def protect_private_responses(response):
        from flask import request

        if request.path.startswith(
            ("/api/auth/", "/api/leaves")
        ):
            response.headers["Cache-Control"] = "no-store"

        return response

    app.logger.info(
        "event=application_started "
        "testing=%s "
        "database=%s "
        "cache_type=%s "
        "cache_ttl=%s "
        "log_level=%s",
        app.testing,
        db_engine_name(app),
        app.config["CACHE_TYPE"],
        app.config["CACHE_DEFAULT_TIMEOUT"],
        app.config["LOG_LEVEL"]
    )

    return app


def db_engine_name(app):
    with app.app_context():
        return db.engine.dialect.name