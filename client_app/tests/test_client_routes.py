from unittest.mock import Mock

import pytest
import requests


LOGIN_PAYLOAD = {
    "email": "employee1@example.com",
    "password": "TestPassword123!"
}

LEAVE_PAYLOAD = {
    "leave_type": "Casual",
    "start_date": "2027-04-10",
    "end_date": "2027-04-12",
    "reason": "Personal work"
}


def mock_api(monkeypatch, status, payload):
    response = Mock()
    response.status_code = status
    response.json.return_value = payload

    transport = Mock(return_value=response)

    monkeypatch.setattr(
        "client_app.app.services.api_service.requests.request",
        transport
    )

    return transport


# Authentication and Protected Routes

def test_index_redirects_to_login(client):
    response = client.get("/")

    assert response.status_code == 302
    assert response.location.endswith("/login")


def test_login_page(client):
    response = client.get("/login")

    assert response.status_code == 200
    assert b"Sign in" in response.data
    assert b"csrf-token" in response.data


def test_unauthenticated_dashboard(client):
    response = client.get("/dashboard")

    assert response.status_code == 302
    assert response.location.endswith("/login")


def test_unauthenticated_ajax(client):
    response = client.get("/ajax/leaves")

    assert response.status_code == 401
    assert response.json["success"] is False


def test_successful_login(
    client, csrf_headers, employee_user, monkeypatch
):
    transport = mock_api(
        monkeypatch,
        200,
        {
            "success": True,
            "data": {
                "access_token": "synthetic-jwt",
                "user": employee_user
            }
        }
    )

    response = client.post(
        "/ajax/login",
        json=LOGIN_PAYLOAD,
        headers=csrf_headers
    )

    assert response.status_code == 200
    assert response.json["redirect"] == "/dashboard"

    assert "access_token" not in response.json
    assert b"synthetic-jwt" not in response.data

    with client.session_transaction() as session:
        assert session["access_token"] == "synthetic-jwt"
        assert session["user"]["role"] == "Employee"

    cookie = client.get_cookie(
        "leave_management_session"
    )

    assert cookie is not None
    assert "synthetic-jwt" not in cookie.value
    assert cookie.http_only is True
    assert cookie.same_site == "Lax"

    assert transport.call_args.kwargs["json"] == LOGIN_PAYLOAD
    assert "Authorization" not in transport.call_args.kwargs["headers"]


def test_invalid_credentials(
    client, csrf_headers, monkeypatch
):
    mock_api(
        monkeypatch,
        401,
        {
            "success": False,
            "message": "Invalid email or password."
        }
    )

    response = client.post(
        "/ajax/login",
        json=LOGIN_PAYLOAD,
        headers=csrf_headers
    )

    assert response.status_code == 401

    with client.session_transaction() as session:
        assert "access_token" not in session


def test_login_requires_csrf(client, monkeypatch):
    transport = mock_api(monkeypatch, 200, {})

    response = client.post(
        "/ajax/login",
        json=LOGIN_PAYLOAD
    )

    assert response.status_code == 400
    transport.assert_not_called()


def test_invalid_login_body(client, csrf_headers):
    response = client.post(
        "/ajax/login",
        json=["invalid"],
        headers=csrf_headers
    )

    assert response.status_code == 400


# Dashboard and Role-Specific Rendering

@pytest.mark.parametrize(
    "role, expected_text, absent_text",
    [
        (
            "Employee",
            b"Apply for Leave",
            b'id="decisionForm"'
        ),
        (
            "Admin",
            b"All Leave Requests",
            b'id="leaveForm"'
        )
    ]
)
def test_role_specific_dashboard(
    authenticated_client,
    employee_user,
    monkeypatch,
    role,
    expected_text,
    absent_text
):
    user = {
        **employee_user,
        "role": role
    }

    mock_api(
        monkeypatch,
        200,
        {
            "success": True,
            "data": user
        }
    )

    response = authenticated_client.get("/dashboard")

    assert response.status_code == 200
    assert expected_text in response.data
    assert absent_text not in response.data
    assert b"synthetic-employee-jwt" not in response.data


def test_expired_token_redirects_to_login(
    authenticated_client, monkeypatch
):
    mock_api(
        monkeypatch,
        401,
        {
            "success": False,
            "message": "Session expired."
        }
    )

    response = authenticated_client.get("/dashboard")

    assert response.status_code == 302
    assert response.location.endswith("/login")

    with authenticated_client.session_transaction() as session:
        assert "access_token" not in session
        assert "user" not in session


# Logout and Session Clearing

def test_logout_clears_session(
    authenticated_client, csrf_headers
):
    response = authenticated_client.post(
        "/ajax/logout",
        headers=csrf_headers
    )

    assert response.status_code == 200
    assert response.json["redirect"] == "/login"

    with authenticated_client.session_transaction() as session:
        assert "access_token" not in session
        assert "user" not in session

    protected = authenticated_client.get("/dashboard")

    assert protected.status_code == 302
    assert protected.location.endswith("/login")


def test_logout_requires_csrf(authenticated_client):
    response = authenticated_client.post("/ajax/logout")

    assert response.status_code == 400

    with authenticated_client.session_transaction() as session:
        assert "access_token" in session


# AJAX Proxy and Authorization

def test_ajax_list_forwards_jwt_and_filters(
    authenticated_client, monkeypatch
):
    transport = mock_api(
        monkeypatch,
        200,
        {
            "success": True,
            "data": []
        }
    )

    response = authenticated_client.get(
        "/ajax/leaves?status=Pending"
    )

    assert response.status_code == 200
    assert response.json["data"] == []

    arguments = transport.call_args.kwargs

    assert arguments["method"] == "GET"

    assert arguments["headers"]["Authorization"] == (
        "Bearer synthetic-employee-jwt"
    )

    assert arguments["params"] == [
        ("status", "Pending")
    ]


@pytest.mark.parametrize(
    "method, path, payload, expected_status",
    [
        ("POST", "/ajax/leaves", LEAVE_PAYLOAD, 201),
        ("GET", "/ajax/leaves/1", None, 200),
        ("PUT", "/ajax/leaves/1", LEAVE_PAYLOAD, 200),
        ("DELETE", "/ajax/leaves/1", None, 200),
        (
            "PATCH",
            "/ajax/leaves/1/decision",
            {"status": "Approved"},
            200
        )
    ]
)
def test_ajax_proxy_routes(
    authenticated_client,
    csrf_headers,
    monkeypatch,
    method,
    path,
    payload,
    expected_status
):
    transport = mock_api(
        monkeypatch,
        expected_status,
        {
            "success": True,
            "data": {"id": 1}
        }
    )

    response = authenticated_client.open(
        path,
        method=method,
        json=payload,
        headers=csrf_headers
    )

    assert response.status_code == expected_status

    arguments = transport.call_args.kwargs

    assert arguments["method"] == method

    assert arguments["url"] == (
        "http://127.0.0.1:5001"
        + path.replace("/ajax/", "/api/", 1)
    )

    assert arguments["json"] == payload


@pytest.mark.parametrize(
    "method, path",
    [
        ("POST", "/ajax/leaves"),
        ("PUT", "/ajax/leaves/1"),
        ("DELETE", "/ajax/leaves/1"),
        ("PATCH", "/ajax/leaves/1/decision")
    ]
)
def test_mutations_require_csrf(
    authenticated_client, monkeypatch, method, path
):
    transport = mock_api(monkeypatch, 200, {})

    response = authenticated_client.open(
        path,
        method=method,
        json={}
    )

    assert response.status_code == 400
    transport.assert_not_called()


def test_api_authorization_denial_is_preserved(
    authenticated_client, csrf_headers, monkeypatch
):
    mock_api(
        monkeypatch,
        403,
        {
            "success": False,
            "message": "Permission denied."
        }
    )

    response = authenticated_client.patch(
        "/ajax/leaves/1/decision",
        json={"status": "Approved"},
        headers=csrf_headers
    )

    assert response.status_code == 403
    assert response.json["success"] is False


def test_ajax_expired_token_clears_session(
    authenticated_client, monkeypatch
):
    mock_api(
        monkeypatch,
        401,
        {
            "success": False,
            "message": "Session expired."
        }
    )

    response = authenticated_client.get("/ajax/leaves")

    assert response.status_code == 401

    with authenticated_client.session_transaction() as session:
        assert "access_token" not in session


# API Failure Handling

@pytest.mark.parametrize(
    "exception, expected_status",
    [
        (requests.Timeout(), 504),
        (requests.ConnectionError(), 503)
    ]
)
def test_api_connection_failure(
    authenticated_client,
    monkeypatch,
    exception,
    expected_status
):
    transport = Mock(side_effect=exception)

    monkeypatch.setattr(
        "client_app.app.services.api_service.requests.request",
        transport
    )

    response = authenticated_client.get("/ajax/leaves")

    assert response.status_code == expected_status
    assert response.json["success"] is False


def test_invalid_api_response(
    authenticated_client, monkeypatch
):
    mock_api(monkeypatch, 200, ["invalid"])

    response = authenticated_client.get("/ajax/leaves")

    assert response.status_code == 502
    assert response.json["success"] is False


def test_security_response_headers(client):
    response = client.get("/login")

    assert response.headers["Cache-Control"] == "no-store"

    assert response.headers["X-Content-Type-Options"] == (
        "nosniff"
    )

    assert response.headers["X-Frame-Options"] == "DENY"