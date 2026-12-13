from functools import wraps

from flask import g, current_app
from flask_jwt_extended import (
    verify_jwt_in_request,
    get_jwt_identity
)

from ..extensions import db
from ..models import Employee
from .responses import error_response


def authenticated_user_required(view_function):

    @wraps(view_function)
    def wrapper(*args, **kwargs):
        verify_jwt_in_request()

        identity = get_jwt_identity()

        try:
            employee_id = int(identity)

        except (TypeError, ValueError):
            return error_response(
                "Invalid authentication token.",
                401
            )

        employee = db.session.get(
            Employee,
            employee_id
        )

        if employee is None or not employee.is_active:
            current_app.logger.warning(
                "event=authentication_denied actor_id=%s",
                employee_id
            )

            return error_response(
                "Authentication required.",
                401
            )

        g.current_employee = employee

        return view_function(*args, **kwargs)

    return wrapper


def roles_required(*allowed_roles):

    def decorator(view_function):

        @wraps(view_function)
        @authenticated_user_required
        def wrapper(*args, **kwargs):
            employee = g.current_employee

            if employee.role not in allowed_roles:
                current_app.logger.warning(
                    "event=authorization_denied "
                    "actor_id=%s role=%s action=%s",
                    employee.id,
                    employee.role,
                    view_function.__name__
                )

                return error_response(
                    "You do not have permission "
                    "to perform this action.",
                    403
                )

            return view_function(*args, **kwargs)

        return wrapper

    return decorator