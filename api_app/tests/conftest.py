from datetime import date

import pytest
from sqlalchemy.pool import StaticPool

from api_app.app import create_app
from api_app.app.extensions import db
from api_app.app.models import Employee, LeaveRequest


@pytest.fixture
def app():
    application = create_app({
        "TESTING": True,
        "SQLALCHEMY_DATABASE_URI": "sqlite:///:memory:",
        "SQLALCHEMY_ENGINE_OPTIONS": {
            "poolclass": StaticPool,
            "connect_args": {
                "check_same_thread": False
            }
        },
        "SECRET_KEY": "test-only-api-secret-key-not-for-production",
        "JWT_SECRET_KEY": "test-only-jwt-secret-key-not-for-production",
        "CACHE_TYPE": "SimpleCache",
        "CACHE_DEFAULT_TIMEOUT": 60
    })

    with application.app_context():
        db.create_all()

    yield application

    with application.app_context():
        db.session.remove()
        db.drop_all()


@pytest.fixture
def client(app):
    return app.test_client()


@pytest.fixture
def test_users(app):
    users = {}

    accounts = [
        ("admin", "Test Admin", "admin@example.com", "Admin"),
        ("employee1", "Employee One", "employee1@example.com", "Employee"),
        ("employee2", "Employee Two", "employee2@example.com", "Employee")
    ]

    with app.app_context():
        for key, name, email, role in accounts:
            user = Employee(
                full_name=name,
                email=email,
                role=role,
                is_active=True
            )

            user.set_password("TestPassword123!")

            db.session.add(user)
            db.session.flush()

            users[key] = user.id

        db.session.commit()

    return users


@pytest.fixture
def pending_leave(app, test_users):
    with app.app_context():
        leave = LeaveRequest(
            employee_id=test_users["employee1"],
            leave_type="Casual",
            start_date=date(2027, 1, 10),
            end_date=date(2027, 1, 12),
            reason="Personal work"
        )

        db.session.add(leave)
        db.session.commit()

        return leave.id


@pytest.fixture
def employee_token(client, test_users):
    response = client.post(
        "/api/auth/login",
        json={
            "email": "employee1@example.com",
            "password": "TestPassword123!"
        }
    )

    assert response.status_code == 200

    return response.get_json()["data"]["access_token"]


@pytest.fixture
def employee2_token(client, test_users):
    response = client.post(
        "/api/auth/login",
        json={
            "email": "employee2@example.com",
            "password": "TestPassword123!"
        }
    )

    assert response.status_code == 200

    return response.get_json()["data"]["access_token"]


@pytest.fixture
def admin_token(client, test_users):
    response = client.post(
        "/api/auth/login",
        json={
            "email": "admin@example.com",
            "password": "TestPassword123!"
        }
    )

    assert response.status_code == 200

    return response.get_json()["data"]["access_token"]


@pytest.fixture
def auth_headers():
    def build_headers(token):
        return {
            "Authorization": f"Bearer {token}"
        }

    return build_headers

@pytest.fixture
def valid_leave_payload():
    return {
        "leave_type": "Casual",
        "start_date": "2027-01-10",
        "end_date": "2027-01-12",
        "reason": "Personal work"
    }


@pytest.fixture
def other_employee_leave(app, test_users):
    with app.app_context():
        leave = LeaveRequest(
            employee_id=test_users["employee2"],
            leave_type="Sick",
            start_date=date(2027, 1, 15),
            end_date=date(2027, 1, 17),
            reason="Medical appointment"
        )

        db.session.add(leave)
        db.session.commit()

        return leave.id


@pytest.fixture
def approved_leave(app, test_users):
    with app.app_context():
        leave = LeaveRequest(
            employee_id=test_users["employee1"],
            leave_type="Annual",
            start_date=date(2027, 2, 10),
            end_date=date(2027, 2, 15),
            reason="Family vacation",
            status="Approved",
            admin_comment="Approved for vacation"
        )

        db.session.add(leave)
        db.session.commit()

        return leave.id