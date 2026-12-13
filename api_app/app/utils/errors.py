from flask import current_app
from werkzeug.exceptions import HTTPException

from ..extensions import db, jwt
from .responses import error_response


def register_error_handlers(app):

    @jwt.unauthorized_loader
    def missing_token_callback(reason):
        return error_response(
            "Authentication required.",
            401
        )

    @jwt.invalid_token_loader
    def invalid_token_callback(reason):
        return error_response(
            "Invalid authentication token.",
            401
        )

    @jwt.expired_token_loader
    def expired_token_callback(jwt_header, jwt_payload):
        return error_response(
            "Your session has expired. Please log in again.",
            401
        )

    @jwt.revoked_token_loader
    def revoked_token_callback(jwt_header, jwt_payload):
        return error_response(
            "Authentication token is no longer valid.",
            401
        )

    @app.errorhandler(HTTPException)
    def handle_http_error(error):
        messages = {
            400: "Invalid request.",
            401: "Authentication required.",
            403: "Permission denied.",
            404: "Resource not found.",
            405: "HTTP method not allowed.",
            413: "Request payload is too large.",
            415: "Unsupported media type."
        }

        return error_response(
            messages.get(
                error.code,
                "Request could not be completed."
            ),
            error.code
        )

    @app.errorhandler(Exception)
    def handle_unexpected_error(error):
        db.session.rollback()

        current_app.logger.exception(
            "event=unexpected_application_error"
        )

        return error_response(
            "An unexpected server error occurred.",
            500
        )