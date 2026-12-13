import pytest

from cachelib.file import FileSystemCache

from client_app.app import create_app


@pytest.fixture
def app(tmp_path):
    application = create_app({
        "TESTING": True,
        "SECRET_KEY": "test-only-client-secret-key-not-for-production",
        "SESSION_CACHELIB": FileSystemCache(
            cache_dir=str(tmp_path / "sessions"),
            threshold=100
        ),
        "SESSION_COOKIE_SECURE": False,
        "WTF_CSRF_ENABLED": True,
        "API_BASE_URL": "http://127.0.0.1:5001"
    })

    return application


@pytest.fixture
def client(app):
    return app.test_client()


@pytest.fixture
def employee_user():
    return {
        "id": 2,
        "full_name": "Employee One",
        "email": "employee1@example.com",
        "role": "Employee"
    }


@pytest.fixture
def admin_user():
    return {
        "id": 1,
        "full_name": "Test Admin",
        "email": "admin@example.com",
        "role": "Admin"
    }


@pytest.fixture
def csrf_headers(client):
    from flask_wtf.csrf import generate_csrf

    with client.session_transaction() as session:
        session["csrf_token"] = "test-csrf-token"

    with client.application.test_request_context():
        from flask import session

        session["csrf_token"] = "test-csrf-token"
        token = generate_csrf()

    return {
        "X-CSRFToken": token
    }


@pytest.fixture
def authenticated_client(client, employee_user):
    with client.session_transaction() as session:
        session["access_token"] = "synthetic-employee-jwt"
        session["user"] = employee_user
        session.permanent = True

    return client