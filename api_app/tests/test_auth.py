from datetime import timedelta

import pytest

from flask_jwt_extended import create_access_token

from api_app.app.extensions import db
from api_app.app.models import Employee


@pytest.mark.parametrize(
    "email, expected_role",
    [
        ("employee1@example.com", "Employee"),
        ("admin@example.com", "Admin")
    ]
)
def test_successful_login(
    client, test_users, email, expected_role
):
    response = client.post(
        "/api/auth/login",
        json={
            "email": email,
            "password": "TestPassword123!"
        }
    )

    assert response.status_code == 200

    body = response.get_json()

    assert body["success"] is True
    assert body["data"]["access_token"]
    assert body["data"]["user"]["role"] == expected_role
    assert body["data"]["user"]["email"] == email
    assert "password_hash" not in body["data"]["user"]
    assert response.headers["Cache-Control"] == "no-store"


def test_login_normalizes_email(client, test_users):
    response = client.post(
        "/api/auth/login",
        json={
            "email": "  EMPLOYEE1@EXAMPLE.COM  ",
            "password": "TestPassword123!"
        }
    )

    assert response.status_code == 200

    assert (
        response.get_json()["data"]["user"]["email"]
        == "employee1@example.com"
    )


@pytest.mark.parametrize(
    "email, password",
    [
        ("employee1@example.com", "WrongPassword"),
        ("unknown@example.com", "TestPassword123!")
    ]
)
def test_invalid_credentials(
    client, test_users, email, password
):
    response = client.post(
        "/api/auth/login",
        json={
            "email": email,
            "password": password
        }
    )

    assert response.status_code == 401

    body = response.get_json()

    assert body["success"] is False
    assert body["message"] == "Invalid email or password."
    assert "data" not in body


@pytest.mark.parametrize(
    "payload",
    [
        {},
        {"email": "employee1@example.com"},
        {"email": "", "password": "TestPassword123!"},
        {"email": 123, "password": "TestPassword123!"},
        {"email": "employee1@example.com", "password": []}
    ]
)
def test_invalid_login_payload(client, payload):
    response = client.post(
        "/api/auth/login",
        json=payload
    )

    assert response.status_code == 400
    assert response.get_json()["success"] is False
    assert "errors" in response.get_json()


def test_malformed_login_json(client):
    response = client.post(
        "/api/auth/login",
        data="{invalid-json",
        content_type="application/json"
    )

    assert response.status_code == 400
    assert response.get_json()["success"] is False


def test_inactive_employee_cannot_login(
    app, client, test_users
):
    with app.app_context():
        employee = db.session.get(
            Employee,
            test_users["employee1"]
        )

        employee.is_active = False
        db.session.commit()

    response = client.post(
        "/api/auth/login",
        json={
            "email": "employee1@example.com",
            "password": "TestPassword123!"
        }
    )

    assert response.status_code == 401

    assert (
        response.get_json()["message"]
        == "Invalid email or password."
    )


def test_current_authenticated_user(
    client, employee_token, auth_headers, test_users
):
    response = client.get(
        "/api/auth/me",
        headers=auth_headers(employee_token)
    )

    assert response.status_code == 200

    user = response.get_json()["data"]

    assert user["id"] == test_users["employee1"]
    assert user["role"] == "Employee"
    assert "password_hash" not in user
    assert response.headers["Cache-Control"] == "no-store"


def test_missing_token_rejected(client):
    response = client.get("/api/auth/me")

    assert response.status_code == 401
    assert response.get_json()["success"] is False


def test_invalid_token_rejected(client, auth_headers):
    response = client.get(
        "/api/auth/me",
        headers=auth_headers("invalid.jwt.token")
    )

    assert response.status_code == 401
    assert response.get_json()["success"] is False


def test_expired_token_rejected(
    app, client, test_users, auth_headers
):
    with app.app_context():
        expired_token = create_access_token(
            identity=str(test_users["employee1"]),
            expires_delta=timedelta(seconds=-60)
        )

    response = client.get(
        "/api/auth/me",
        headers=auth_headers(expired_token)
    )

    assert response.status_code == 401

    assert (
        response.get_json()["message"]
        == "Your session has expired. Please log in again."
    )


def test_deactivated_user_existing_token_rejected(
    app, client, employee_token,
    test_users, auth_headers
):
    with app.app_context():
        employee = db.session.get(
            Employee,
            test_users["employee1"]
        )

        employee.is_active = False
        db.session.commit()

    response = client.get(
        "/api/auth/me",
        headers=auth_headers(employee_token)
    )

    assert response.status_code == 401


def test_current_role_retrieved_from_database(
    app, client, admin_token,
    test_users, auth_headers
):
    with app.app_context():
        employee = db.session.get(
            Employee,
            test_users["admin"]
        )

        employee.role = "Employee"
        db.session.commit()

    response = client.get(
        "/api/auth/me",
        headers=auth_headers(admin_token)
    )

    assert response.status_code == 200

    assert (
        response.get_json()["data"]["role"]
        == "Employee"
    )


def test_unknown_endpoint_returns_json(client):
    response = client.get("/api/nonexistent")

    assert response.status_code == 404
    assert response.is_json
    assert response.get_json()["success"] is False


def test_unsupported_method_returns_json(client):
    response = client.get("/api/auth/login")

    assert response.status_code == 405
    assert response.is_json
    assert response.get_json()["success"] is False