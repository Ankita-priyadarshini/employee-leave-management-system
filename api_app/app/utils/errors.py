from flask import current_app
from werkzeug.exceptions import HTTPException

from ..extensions import db, jwt
from .responses import error_response


def register_error_handlers(app):

    @jwt.unauthorized_loader
    def missing_token_callback(reason):
        current_app.logger.warning(
            "event=authentication_denied "
            "reason=missing_or_invalid_authorization"
        )

        return error_response(
            "Authentication required.",
            401
        )

    @jwt.invalid_token_loader
    def invalid_token_callback(reason):
        current_app.logger.warning(
            "event=authentication_denied "
            "reason=invalid_token"
        )

        return error_response(
            "Invalid authentication token.",
            401
        )

    @jwt.expired_token_loader
    def expired_token_callback(jwt_header, jwt_payload):
        current_app.logger.warning(
            "event=authentication_denied "
            "reason=expired_token"
        )

        return error_response(
            "Your session has expired. Please log in again.",
            401
        )

    @jwt.revoked_token_loader
    def revoked_token_callback(jwt_header, jwt_payload):
        current_app.logger.warning(
            "event=authentication_denied "
            "reason=revoked_token"
        )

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

        if error.code >= 500:
            current_app.logger.error(
                "event=http_server_error status=%s",
                error.code
            )
        else:
            current_app.logger.warning(
                "event=http_request_error status=%s",
                error.code
            )

        response, status_code = error_response(
            messages.get(
                error.code,
                "Request could not be completed."
            ),
            error.code
        )

        original_response = error.get_response()

        for header, value in original_response.headers:
            if header.lower() not in (
                "content-type",
                "content-length"
            ):
                response.headers.add(header, value)

        return response, status_code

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