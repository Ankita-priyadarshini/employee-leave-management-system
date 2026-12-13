import pytest
from sqlalchemy import select, func

from api_app.app.extensions import db
from api_app.app.models import LeaveRequest


def test_employee_sees_only_own_leaves(
    client, employee_token, auth_headers,
    pending_leave, other_employee_leave, approved_leave
):
    response = client.get(
        "/api/leaves",
        headers=auth_headers(employee_token)
    )

    assert response.status_code == 200

    leave_ids = {
        leave["id"]
        for leave in response.get_json()["data"]
    }

    assert leave_ids == {
        pending_leave,
        approved_leave
    }

    assert other_employee_leave not in leave_ids


def test_admin_sees_all_leaves(
    client, admin_token, auth_headers,
    pending_leave, other_employee_leave, approved_leave
):
    response = client.get(
        "/api/leaves",
        headers=auth_headers(admin_token)
    )

    assert response.status_code == 200

    leave_ids = {
        leave["id"]
        for leave in response.get_json()["data"]
    }

    assert leave_ids == {
        pending_leave,
        other_employee_leave,
        approved_leave
    }


@pytest.mark.parametrize(
    "method",
    ["GET", "PUT", "DELETE"]
)
def test_employee_cannot_access_other_employee_leave(
    app, client, employee_token, auth_headers,
    other_employee_leave, valid_leave_payload, method
):
    kwargs = {
        "headers": auth_headers(employee_token)
    }

    if method == "PUT":
        kwargs["json"] = valid_leave_payload

    response = client.open(
        f"/api/leaves/{other_employee_leave}",
        method=method,
        **kwargs
    )

    assert response.status_code == 404
    assert response.get_json()["success"] is False

    with app.app_context():
        saved = db.session.get(
            LeaveRequest,
            other_employee_leave
        )

        assert saved is not None
        assert saved.reason == "Medical appointment"
        assert saved.leave_type == "Sick"
        assert saved.status == "Pending"


def test_employee_cannot_filter_other_employee(
    client, employee_token, auth_headers, test_users
):
    employee_id = test_users["employee2"]

    response = client.get(
        f"/api/leaves?employee_id={employee_id}",
        headers=auth_headers(employee_token)
    )

    assert response.status_code == 400
    assert "employee_id" in response.get_json()["errors"]


def test_admin_can_view_employee_leave(
    client, admin_token,
    auth_headers, other_employee_leave
):
    response = client.get(
        f"/api/leaves/{other_employee_leave}",
        headers=auth_headers(admin_token)
    )

    assert response.status_code == 200

    assert (
        response.get_json()["data"]["id"]
        == other_employee_leave
    )


@pytest.mark.parametrize(
    "status",
    ["Approved", "Rejected"]
)
def test_employee_cannot_decide_own_leave(
    app, client, employee_token,
    auth_headers, pending_leave, status
):
    response = client.patch(
        f"/api/leaves/{pending_leave}/decision",
        json={
            "status": status,
            "admin_comment": "Unauthorized decision"
        },
        headers=auth_headers(employee_token)
    )

    assert response.status_code == 403

    with app.app_context():
        saved = db.session.get(
            LeaveRequest,
            pending_leave
        )

        assert saved.status == "Pending"
        assert saved.admin_comment is None


def test_employee_cannot_decide_other_employee_leave(
    app, client, employee_token,
    auth_headers, other_employee_leave
):
    response = client.patch(
        f"/api/leaves/{other_employee_leave}/decision",
        json={"status": "Approved"},
        headers=auth_headers(employee_token)
    )

    assert response.status_code == 403

    with app.app_context():
        saved = db.session.get(
            LeaveRequest,
            other_employee_leave
        )

        assert saved.status == "Pending"


@pytest.mark.parametrize(
    "field, value",
    [
        ("status", "Approved"),
        ("admin_comment", "Unauthorized comment"),
        ("employee_id", 999999)
    ]
)
def test_employee_cannot_inject_protected_create_fields(
    app, client, employee_token, auth_headers,
    valid_leave_payload, field, value
):
    valid_leave_payload[field] = value

    response = client.post(
        "/api/leaves",
        json=valid_leave_payload,
        headers=auth_headers(employee_token)
    )

    assert response.status_code == 400
    assert "fields" in response.get_json()["errors"]

    with app.app_context():
        count = db.session.scalar(
            select(func.count(LeaveRequest.id))
        )

        assert count == 0


@pytest.mark.parametrize(
    "field, value",
    [
        ("status", "Approved"),
        ("admin_comment", "Unauthorized comment"),
        ("employee_id", 999999)
    ]
)
def test_employee_cannot_inject_protected_update_fields(
    app, client, employee_token, auth_headers,
    pending_leave, valid_leave_payload,
    test_users, field, value
):
    valid_leave_payload[field] = value

    response = client.put(
        f"/api/leaves/{pending_leave}",
        json=valid_leave_payload,
        headers=auth_headers(employee_token)
    )

    assert response.status_code == 400

    with app.app_context():
        saved = db.session.get(
            LeaveRequest,
            pending_leave
        )

        assert saved.status == "Pending"
        assert saved.admin_comment is None

        assert (
            saved.employee_id
            == test_users["employee1"]
        )


@pytest.mark.parametrize(
    "method",
    ["PUT", "DELETE"]
)
def test_employee_cannot_modify_approved_leave(
    app, client, employee_token,
    auth_headers, approved_leave,
    valid_leave_payload, method
):
    kwargs = {
        "headers": auth_headers(employee_token)
    }

    if method == "PUT":
        kwargs["json"] = valid_leave_payload

    response = client.open(
        f"/api/leaves/{approved_leave}",
        method=method,
        **kwargs
    )

    assert response.status_code == 400

    with app.app_context():
        saved = db.session.get(
            LeaveRequest,
            approved_leave
        )

        assert saved is not None
        assert saved.status == "Approved"
        assert saved.reason == "Family vacation"


@pytest.mark.parametrize(
    "status",
    ["Approved", "Rejected"]
)
def test_admin_can_decide_pending_leave(
    app, client, admin_token, employee_token,
    auth_headers, pending_leave, status
):
    response = client.patch(
        f"/api/leaves/{pending_leave}/decision",
        json={
            "status": status,
            "admin_comment": "  Reviewed by Admin  "
        },
        headers=auth_headers(admin_token)
    )

    assert response.status_code == 200

    leave = response.get_json()["data"]

    assert leave["status"] == status
    assert leave["admin_comment"] == "Reviewed by Admin"

    with app.app_context():
        saved = db.session.get(
            LeaveRequest,
            pending_leave
        )

        assert saved.status == status
        assert saved.admin_comment == "Reviewed by Admin"

    response = client.get(
        f"/api/leaves/{pending_leave}",
        headers=auth_headers(employee_token)
    )

    assert response.status_code == 200
    assert response.get_json()["data"]["status"] == status


def test_admin_comment_is_optional(
    client, admin_token,
    auth_headers, pending_leave
):
    response = client.patch(
        f"/api/leaves/{pending_leave}/decision",
        json={"status": "Approved"},
        headers=auth_headers(admin_token)
    )

    assert response.status_code == 200

    assert (
        response.get_json()["data"]["admin_comment"]
        is None
    )


@pytest.mark.parametrize(
    "payload",
    [
        {"status": "Pending"},
        {"status": "Invalid"},
        {"status": "approved"},
        {"status": "Approved", "admin_comment": 123},
        {"status": "Rejected", "admin_comment": "x" * 1001},
        {"status": "Approved", "employee_id": 999999},
        {}
    ]
)
def test_invalid_admin_decision(
    app, client, admin_token,
    auth_headers, pending_leave, payload
):
    response = client.patch(
        f"/api/leaves/{pending_leave}/decision",
        json=payload,
        headers=auth_headers(admin_token)
    )

    assert response.status_code == 400

    with app.app_context():
        saved = db.session.get(
            LeaveRequest,
            pending_leave
        )

        assert saved.status == "Pending"
        assert saved.admin_comment is None


@pytest.mark.parametrize(
    "initial_status, next_status",
    [
        ("Approved", "Rejected"),
        ("Rejected", "Approved"),
        ("Approved", "Approved"),
        ("Rejected", "Rejected")
    ]
)
def test_admin_cannot_decide_twice(
    app, client, admin_token,
    auth_headers, pending_leave,
    initial_status, next_status
):
    headers = auth_headers(admin_token)
    url = f"/api/leaves/{pending_leave}/decision"

    first_response = client.patch(
        url,
        json={
            "status": initial_status,
            "admin_comment": "Original decision"
        },
        headers=headers
    )

    assert first_response.status_code == 200

    second_response = client.patch(
        url,
        json={
            "status": next_status,
            "admin_comment": "Attempted overwrite"
        },
        headers=headers
    )

    assert second_response.status_code == 400

    with app.app_context():
        saved = db.session.get(
            LeaveRequest,
            pending_leave
        )

        assert saved.status == initial_status
        assert saved.admin_comment == "Original decision"


@pytest.mark.parametrize(
    "method",
    ["POST", "PUT", "DELETE"]
)
def test_admin_cannot_perform_employee_mutations(
    app, client, admin_token, auth_headers,
    pending_leave, valid_leave_payload, method
):
    url = "/api/leaves"

    if method != "POST":
        url += f"/{pending_leave}"

    kwargs = {
        "headers": auth_headers(admin_token)
    }

    if method in ("POST", "PUT"):
        kwargs["json"] = valid_leave_payload

    response = client.open(
        url,
        method=method,
        **kwargs
    )

    assert response.status_code == 403

    with app.app_context():
        count = db.session.scalar(
            select(func.count(LeaveRequest.id))
        )

        assert count == 1

        saved = db.session.get(
            LeaveRequest,
            pending_leave
        )

        assert saved is not None
        assert saved.status == "Pending"
        assert saved.reason == "Personal work"


@pytest.mark.parametrize(
    "method, url",
    [
        ("GET", "/api/leaves"),
        ("POST", "/api/leaves"),
        ("GET", "/api/leaves/1"),
        ("PUT", "/api/leaves/1"),
        ("DELETE", "/api/leaves/1"),
        ("PATCH", "/api/leaves/1/decision")
    ]
)
def test_all_leave_endpoints_require_authentication(
    client, method, url
):
    response = client.open(
        url,
        method=method
    )

    assert response.status_code == 401
    assert response.get_json()["success"] is False


@pytest.mark.parametrize(
    "method",
    ["PUT", "DELETE"]
)
def test_employee_cannot_modify_rejected_leave(
    app, client, employee_token, admin_token,
    auth_headers, pending_leave,
    valid_leave_payload, method
):
    decision = client.patch(
        f"/api/leaves/{pending_leave}/decision",
        json={"status": "Rejected"},
        headers=auth_headers(admin_token)
    )

    assert decision.status_code == 200

    kwargs = {
        "headers": auth_headers(employee_token)
    }

    if method == "PUT":
        kwargs["json"] = valid_leave_payload

    response = client.open(
        f"/api/leaves/{pending_leave}",
        method=method,
        **kwargs
    )

    assert response.status_code == 400

    with app.app_context():
        saved = db.session.get(
            LeaveRequest,
            pending_leave
        )

        assert saved is not None
        assert saved.status == "Rejected"