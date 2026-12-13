import logging

from common.logging_config import SafeLogFormatter


def test_application_startup_logging(app, caplog):
    from api_app.app import create_app

    with caplog.at_level(logging.INFO):
        create_app(dict(app.config))

    assert "event=application_started" in caplog.text
    assert "database=sqlite" in caplog.text

    assert app.config["SECRET_KEY"] not in caplog.text
    assert app.config["JWT_SECRET_KEY"] not in caplog.text


def test_successful_login_logging(
    client, test_users, caplog
):
    password = "TestPassword123!"

    with caplog.at_level(logging.INFO):
        response = client.post(
            "/api/auth/login",
            json={
                "email": "employee1@example.com",
                "password": password
            }
        )

    assert response.status_code == 200

    token = response.get_json()["data"]["access_token"]

    assert "event=login_success" in caplog.text

    assert (
        f"actor_id={test_users['employee1']}"
        in caplog.text
    )

    assert password not in caplog.text
    assert token not in caplog.text


def test_failed_login_logging(
    client, test_users, caplog
):
    password = "IncorrectPassword123!"

    with caplog.at_level(logging.WARNING):
        response = client.post(
            "/api/auth/login",
            json={
                "email": "employee1@example.com",
                "password": password
            }
        )

    assert response.status_code == 401
    assert "event=login_failed" in caplog.text
    assert password not in caplog.text


def test_missing_token_logging(client, caplog):
    with caplog.at_level(logging.WARNING):
        response = client.get("/api/leaves")

    assert response.status_code == 401
    assert "event=authentication_denied" in caplog.text


def test_role_denial_logging(
    client, employee_token, auth_headers,
    pending_leave, caplog
):
    with caplog.at_level(logging.WARNING):
        response = client.patch(
            f"/api/leaves/{pending_leave}/decision",
            json={"status": "Approved"},
            headers=auth_headers(employee_token)
        )

    assert response.status_code == 403
    assert "event=authorization_denied" in caplog.text
    assert employee_token not in caplog.text


def test_ownership_denial_logging(
    client, employee_token, auth_headers,
    other_employee_leave, caplog
):
    with caplog.at_level(logging.WARNING):
        response = client.get(
            f"/api/leaves/{other_employee_leave}",
            headers=auth_headers(employee_token)
        )

    assert response.status_code == 404
    assert "event=ownership_denied" in caplog.text

    assert (
        f"request_id={other_employee_leave}"
        in caplog.text
    )


def test_leave_creation_logging(
    client, employee_token, auth_headers,
    valid_leave_payload, test_users, caplog
):
    with caplog.at_level(logging.INFO):
        response = client.post(
            "/api/leaves",
            json=valid_leave_payload,
            headers=auth_headers(employee_token)
        )

    assert response.status_code == 201

    leave_id = response.get_json()["data"]["id"]

    assert "event=leave_created" in caplog.text

    assert (
        f"actor_id={test_users['employee1']}"
        in caplog.text
    )

    assert f"request_id={leave_id}" in caplog.text

    assert (
        "event=cache_invalidated"
        in caplog.text
    )

    assert employee_token not in caplog.text


def test_cache_hit_and_miss_logging(
    client, employee_token, auth_headers, caplog
):
    headers = auth_headers(employee_token)

    with caplog.at_level(logging.INFO):
        first = client.get(
            "/api/leaves",
            headers=headers
        )

        second = client.get(
            "/api/leaves",
            headers=headers
        )

    assert first.status_code == 200
    assert second.status_code == 200

    assert first.headers["X-Cache"] == "MISS"
    assert second.headers["X-Cache"] == "HIT"

    assert "event=cache_miss" in caplog.text
    assert "event=cache_hit" in caplog.text


def test_business_rule_denial_logging(
    client, employee_token, auth_headers,
    approved_leave, caplog
):
    with caplog.at_level(logging.WARNING):
        response = client.delete(
            f"/api/leaves/{approved_leave}",
            headers=auth_headers(employee_token)
        )

    assert response.status_code == 400

    assert (
        "event=business_rule_denied"
        in caplog.text
    )

    assert "action=cancel" in caplog.text


def test_unexpected_error_returns_safe_response(
    app, client, caplog
):
    @app.get("/api/test-unexpected-error")
    def unexpected_error():
        raise RuntimeError(
            "synthetic-sensitive-exception-value"
        )

    with caplog.at_level(logging.ERROR):
        response = client.get(
            "/api/test-unexpected-error"
        )

    assert response.status_code == 500

    assert response.get_json() == {
        "success": False,
        "message": "An unexpected server error occurred."
    }

    assert (
        "event=unexpected_application_error"
        in caplog.text
    )

    error_record = next(
        record
        for record in caplog.records
        if record.getMessage()
        == "event=unexpected_application_error"
    )

    assert error_record.exc_info is not None

    formatter = SafeLogFormatter()

    safe_traceback = formatter.formatException(
        error_record.exc_info
    )

    assert "RuntimeError" in safe_traceback
    assert "unexpected_error" in safe_traceback

    assert (
        "synthetic-sensitive-exception-value"
        not in safe_traceback
    )

    assert (
        "synthetic-sensitive-exception-value"
        not in response.get_data(as_text=True)
    )


def test_method_not_allowed_preserves_allow_header(
    client
):
    response = client.get("/api/auth/login")

    assert response.status_code == 405
    assert "POST" in response.headers["Allow"]
    assert response.get_json()["success"] is False


def test_private_error_response_is_not_cacheable(
    client
):
    response = client.get("/api/leaves")

    assert response.status_code == 401

    assert (
        response.headers["Cache-Control"]
        == "no-store"
    )


def test_log_file_creation_and_rotation(tmp_path):
    from flask import Flask
    from common.logging_config import configure_logging

    application = Flask("rotation_test")

    application.config.update(
        TESTING=False,
        LOG_LEVEL="INFO",
        LOG_DIR=tmp_path,
        LOG_MAX_BYTES=256,
        LOG_BACKUP_COUNT=3
    )

    try:
        configure_logging(application, "rotation_test")

        for index in range(30):
            application.logger.info(
                "event=rotation_test index=%s message=%s",
                index,
                "x" * 100
            )

        log_file = tmp_path / "rotation_test.log"

        assert log_file.exists()

        backup_files = list(
            tmp_path.glob("rotation_test.log.*")
        )

        assert len(backup_files) == 3

        assert (
            "event=rotation_test"
            in log_file.read_text(encoding="utf-8")
        )

    finally:
        for handler in list(application.logger.handlers):
            application.logger.removeHandler(handler)
            handler.close()