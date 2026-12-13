from pathlib import Path

from cachelib.file import FileSystemCache
from flask import Flask, jsonify
from flask_wtf.csrf import CSRFError
from werkzeug.exceptions import HTTPException

from common.logging_config import configure_logging

from .config import Config
from .extensions import server_session, csrf


def create_app(test_config=None):
    app = Flask(__name__)
    app.config.from_object(Config)

    if test_config is not None:
        app.config.update(test_config)

    secret = app.config.get("SECRET_KEY")

    if (
        not isinstance(secret, str)
        or len(secret) < 32
        or secret.startswith("replace-with")
    ):
        raise RuntimeError(
            "CLIENT_SECRET_KEY must contain a secure key."
        )

    configure_logging(app, "client")

    if app.config.get("SESSION_CACHELIB") is None:
        session_directory = (
            Path(app.instance_path) / "sessions"
        )

        session_directory.mkdir(
            parents=True,
            exist_ok=True
        )

        app.config["SESSION_CACHELIB"] = FileSystemCache(
            cache_dir=str(session_directory),
            threshold=500
        )

    server_session.init_app(app)
    csrf.init_app(app)

    from .routes import client_bp

    app.register_blueprint(client_bp)

    @app.errorhandler(CSRFError)
    def handle_csrf_error(error):
        app.logger.warning(
            "event=csrf_validation_failed"
        )

        return jsonify({
            "success": False,
            "message": "Invalid or expired security token. Refresh the page."
        }), 400

    @app.errorhandler(HTTPException)
    def handle_http_error(error):
        response = error.get_response()

        response.set_data(
            app.json.dumps({
                "success": False,
                "message": error.name
            })
        )

        response.content_type = "application/json"

        return response

    @app.errorhandler(Exception)
    def handle_unexpected_error(error):
        app.logger.exception(
            "event=unexpected_client_error"
        )

        return jsonify({
            "success": False,
            "message": "An unexpected error occurred."
        }), 500

    @app.after_request
    def protect_responses(response):
        response.headers["Cache-Control"] = "no-store"
        response.headers["X-Content-Type-Options"] = "nosniff"
        response.headers["X-Frame-Options"] = "DENY"

        return response

    app.logger.info(
        "event=application_started "
        "testing=%s session_type=%s",
        app.testing,
        app.config["SESSION_TYPE"]
    )

    return app