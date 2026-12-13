from flask import (
    Blueprint,
    request,
    g,
    current_app
)

from flask_jwt_extended import create_access_token

from ..services.auth_service import authenticate_employee
from ..utils.security import authenticated_user_required
from ..utils.responses import (
    success_response,
    error_response
)


auth_bp = Blueprint(
    "auth",
    __name__,
    url_prefix="/api/auth"
)


@auth_bp.post("/login")
def login():
    payload = request.get_json(silent=True)

    if not isinstance(payload, dict):
        return error_response(
            "A valid JSON request body is required.",
            400
        )

    email = payload.get("email")
    password = payload.get("password")

    errors = {}

    if (
        not isinstance(email, str)
        or not email.strip()
        or len(email.strip()) > 255
    ):
        errors["email"] = "A valid email is required."

    if (
        not isinstance(password, str)
        or not password
        or len(password) > 1024
    ):
        errors["password"] = "A valid password is required."

    if errors:
        return error_response(
            "Validation failed.",
            400,
            errors
        )

    employee = authenticate_employee(
        email,
        password
    )

    if employee is None:
        current_app.logger.warning(
            "event=login_failed reason=invalid_credentials"
        )

        return error_response(
            "Invalid email or password.",
            401
        )

    access_token = create_access_token(
        identity=str(employee.id)
    )

    current_app.logger.info(
        "event=login_success actor_id=%s role=%s",
        employee.id,
        employee.role
    )

    response, status_code = success_response(
        data={
            "access_token": access_token,
            "user": {
                "id": employee.id,
                "full_name": employee.full_name,
                "email": employee.email,
                "role": employee.role
            }
        },
        message="Login successful."
    )

    response.headers["Cache-Control"] = "no-store"

    return response, status_code


@auth_bp.get("/me")
@authenticated_user_required
def get_current_user():
    employee = g.current_employee

    response, status_code = success_response(
        data={
            "id": employee.id,
            "full_name": employee.full_name,
            "email": employee.email,
            "role": employee.role
        }
    )

    response.headers["Cache-Control"] = "no-store"

    return response, status_code