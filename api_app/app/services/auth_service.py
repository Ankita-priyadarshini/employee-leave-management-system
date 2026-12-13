from sqlalchemy import select
from werkzeug.security import (
    generate_password_hash,
    check_password_hash
)

from ..extensions import db
from ..models import Employee


DUMMY_PASSWORD_HASH = generate_password_hash(
    "dummy-password-not-used-for-authentication"
)


def authenticate_employee(email, password):
    normalized_email = email.strip().lower()

    employee = db.session.scalar(
        select(Employee).where(
            Employee.email == normalized_email
        )
    )

    if employee is None:
        check_password_hash(
            DUMMY_PASSWORD_HASH,
            password
        )
        return None

    password_valid = employee.check_password(password)

    if not password_valid or not employee.is_active:
        return None

    return employee