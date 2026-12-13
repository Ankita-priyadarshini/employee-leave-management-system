from datetime import date

import pytest
from sqlalchemy import inspect, text
from sqlalchemy.exc import IntegrityError

from api_app.app.extensions import db
from api_app.app.models import Employee, LeaveRequest


def test_database_schema(app):
    with app.app_context():
        tables = set(inspect(db.engine).get_table_names())

        assert tables == {"employees", "leave_requests"}

        foreign_keys = inspect(db.engine).get_foreign_keys(
            "leave_requests"
        )

        assert any(
            fk["constrained_columns"] == ["employee_id"]
            and fk["referred_table"] == "employees"
            and fk["referred_columns"] == ["id"]
            for fk in foreign_keys
        )

        assert db.session.execute(
            text("PRAGMA foreign_keys")
        ).scalar() == 1


def test_password_hashing(app, test_users):
    with app.app_context():
        employee = db.session.get(
            Employee,
            test_users["employee1"]
        )

        assert employee.password_hash != "TestPassword123!"
        assert employee.check_password("TestPassword123!")
        assert not employee.check_password("WrongPassword")
        assert "password_hash" not in employee.to_dict()


def test_employee_leave_relationship(
    app, test_users, pending_leave
):
    with app.app_context():
        employee = db.session.get(
            Employee,
            test_users["employee1"]
        )

        leave = db.session.get(
            LeaveRequest,
            pending_leave
        )

        assert leave in employee.leave_requests
        assert leave.employee.id == employee.id
        assert leave.employee_id == employee.id
        assert leave.status == "Pending"
        assert leave.admin_comment is None


def test_duplicate_email_rejected(app, test_users):
    with app.app_context():
        employee = Employee(
            full_name="Duplicate Employee",
            email="employee1@example.com",
            role="Employee"
        )

        employee.set_password("TestPassword123!")

        db.session.add(employee)

        with pytest.raises(IntegrityError):
            db.session.commit()

        db.session.rollback()


def test_invalid_employee_role_rejected(app):
    with app.app_context():
        employee = Employee(
            full_name="Invalid Role",
            email="invalid@example.com",
            role="Manager"
        )

        employee.set_password("TestPassword123!")

        db.session.add(employee)

        with pytest.raises(IntegrityError):
            db.session.commit()

        db.session.rollback()


def test_invalid_foreign_key_rejected(app):
    with app.app_context():
        leave = LeaveRequest(
            employee_id=999999,
            leave_type="Casual",
            start_date=date(2027, 1, 10),
            end_date=date(2027, 1, 12),
            reason="Personal work"
        )

        db.session.add(leave)

        with pytest.raises(IntegrityError):
            db.session.commit()

        db.session.rollback()


def test_invalid_leave_date_range_rejected(
    app, test_users
):
    with app.app_context():
        leave = LeaveRequest(
            employee_id=test_users["employee1"],
            leave_type="Casual",
            start_date=date(2027, 1, 12),
            end_date=date(2027, 1, 10),
            reason="Personal work"
        )

        db.session.add(leave)

        with pytest.raises(IntegrityError):
            db.session.commit()

        db.session.rollback()


def test_invalid_leave_status_rejected(
    app, pending_leave
):
    with app.app_context():
        leave = db.session.get(
            LeaveRequest,
            pending_leave
        )

        leave.status = "Invalid"

        with pytest.raises(IntegrityError):
            db.session.commit()

        db.session.rollback()

        assert leave.status == "Pending"


def test_employee_deletion_with_leave_rejected(
    app, test_users, pending_leave
):
    with app.app_context():
        employee = db.session.get(
            Employee,
            test_users["employee1"]
        )

        db.session.delete(employee)

        with pytest.raises(IntegrityError):
            db.session.commit()

        db.session.rollback()

        assert db.session.get(
            Employee,
            test_users["employee1"]
        ) is not None

        assert db.session.get(
            LeaveRequest,
            pending_leave
        ) is not None