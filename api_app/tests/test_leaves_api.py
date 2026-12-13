from datetime import date

import pytest
from sqlalchemy import select, func

from api_app.app.extensions import db
from api_app.app.models import LeaveRequest


def test_create_leave(
    app, client, employee_token,
    auth_headers, test_users, valid_leave_payload
):
    response = client.post(
        "/api/leaves",
        json=valid_leave_payload,
        headers=auth_headers(employee_token)
    )

    assert response.status_code == 201

    body = response.get_json()
    leave = body["data"]

    assert body["success"] is True
    assert leave["employee_id"] == test_users["employee1"]
    assert leave["leave_type"] == "Casual"
    assert leave["status"] == "Pending"
    assert leave["admin_comment"] is None

    assert response.headers["Location"] == (
        f"/api/leaves/{leave['id']}"
    )

    with app.app_context():
        saved = db.session.get(
            LeaveRequest,
            leave["id"]
        )

        assert saved is not None
        assert saved.reason == valid_leave_payload["reason"]
        assert saved.start_date == date(2027, 1, 10)
        assert saved.end_date == date(2027, 1, 12)


def test_get_leave(
    client, employee_token,
    auth_headers, pending_leave
):
    response = client.get(
        f"/api/leaves/{pending_leave}",
        headers=auth_headers(employee_token)
    )

    assert response.status_code == 200

    leave = response.get_json()["data"]

    assert leave["id"] == pending_leave
    assert leave["status"] == "Pending"
    assert leave["employee_name"] == "Employee One"


def test_list_empty_leaves(
    client, employee_token, auth_headers
):
    response = client.get(
        "/api/leaves",
        headers=auth_headers(employee_token)
    )

    assert response.status_code == 200
    assert response.get_json()["data"] == []


def test_update_pending_leave(
    app, client, employee_token,
    auth_headers, pending_leave, valid_leave_payload
):
    valid_leave_payload.update({
        "leave_type": "Sick",
        "start_date": "2027-01-20",
        "end_date": "2027-01-22",
        "reason": "Updated medical reason"
    })

    response = client.put(
        f"/api/leaves/{pending_leave}",
        json=valid_leave_payload,
        headers=auth_headers(employee_token)
    )

    assert response.status_code == 200

    leave = response.get_json()["data"]

    assert leave["leave_type"] == "Sick"
    assert leave["reason"] == "Updated medical reason"
    assert leave["status"] == "Pending"

    with app.app_context():
        saved = db.session.get(
            LeaveRequest,
            pending_leave
        )

        assert saved.start_date == date(2027, 1, 20)
        assert saved.end_date == date(2027, 1, 22)
        assert saved.reason == "Updated medical reason"


def test_cancel_pending_leave(
    app, client, employee_token,
    auth_headers, pending_leave
):
    response = client.delete(
        f"/api/leaves/{pending_leave}",
        headers=auth_headers(employee_token)
    )

    assert response.status_code == 200
    assert response.get_json()["success"] is True

    with app.app_context():
        assert db.session.get(
            LeaveRequest,
            pending_leave
        ) is None

    response = client.get(
        f"/api/leaves/{pending_leave}",
        headers=auth_headers(employee_token)
    )

    assert response.status_code == 404


def test_same_day_leave_allowed(
    client, employee_token,
    auth_headers, valid_leave_payload
):
    valid_leave_payload["end_date"] = (
        valid_leave_payload["start_date"]
    )

    response = client.post(
        "/api/leaves",
        json=valid_leave_payload,
        headers=auth_headers(employee_token)
    )

    assert response.status_code == 201


def test_leave_input_normalization(
    client, employee_token,
    auth_headers, valid_leave_payload
):
    valid_leave_payload["leave_type"] = "  Casual  "
    valid_leave_payload["reason"] = "  Personal work  "

    response = client.post(
        "/api/leaves",
        json=valid_leave_payload,
        headers=auth_headers(employee_token)
    )

    assert response.status_code == 201

    leave = response.get_json()["data"]

    assert leave["leave_type"] == "Casual"
    assert leave["reason"] == "Personal work"


@pytest.mark.parametrize(
    "missing_field",
    ["leave_type", "start_date", "end_date", "reason"]
)
def test_missing_required_field(
    app, client, employee_token,
    auth_headers, valid_leave_payload, missing_field
):
    valid_leave_payload.pop(missing_field)

    response = client.post(
        "/api/leaves",
        json=valid_leave_payload,
        headers=auth_headers(employee_token)
    )

    assert response.status_code == 400
    assert missing_field in response.get_json()["errors"]

    with app.app_context():
        count = db.session.scalar(
            select(func.count(LeaveRequest.id))
        )

        assert count == 0


@pytest.mark.parametrize(
    "field, invalid_value",
    [
        ("leave_type", "Invalid"),
        ("leave_type", None),
        ("start_date", "10-01-2027"),
        ("start_date", "2027-02-30"),
        ("start_date", 123),
        ("end_date", "2027-01-01"),
        ("reason", "   "),
        ("reason", 123),
        ("reason", "x" * 1001)
    ]
)
def test_invalid_leave_values(
    app, client, employee_token,
    auth_headers, valid_leave_payload,
    field, invalid_value
):
    valid_leave_payload[field] = invalid_value

    response = client.post(
        "/api/leaves",
        json=valid_leave_payload,
        headers=auth_headers(employee_token)
    )

    assert response.status_code == 400
    assert field in response.get_json()["errors"]

    with app.app_context():
        count = db.session.scalar(
            select(func.count(LeaveRequest.id))
        )

        assert count == 0


def test_malformed_leave_json(
    client, employee_token, auth_headers
):
    response = client.post(
        "/api/leaves",
        data="{invalid-json",
        content_type="application/json",
        headers=auth_headers(employee_token)
    )

    assert response.status_code == 400
    assert response.get_json()["success"] is False


def test_invalid_update_preserves_original_record(
    app, client, employee_token,
    auth_headers, pending_leave, valid_leave_payload
):
    valid_leave_payload["end_date"] = "2027-01-01"
    valid_leave_payload["reason"] = "Should not be saved"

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

        assert saved.reason == "Personal work"
        assert saved.end_date == date(2027, 1, 12)


def test_nonexistent_leave_returns_404(
    client, employee_token, auth_headers
):
    response = client.get(
        "/api/leaves/999999",
        headers=auth_headers(employee_token)
    )

    assert response.status_code == 404


def test_filter_by_status(
    client, admin_token, auth_headers,
    pending_leave, approved_leave
):
    response = client.get(
        "/api/leaves?status=Approved",
        headers=auth_headers(admin_token)
    )

    assert response.status_code == 200

    leaves = response.get_json()["data"]

    assert len(leaves) == 1
    assert leaves[0]["id"] == approved_leave
    assert leaves[0]["status"] == "Approved"


def test_filter_by_employee(
    client, admin_token, auth_headers,
    test_users, pending_leave, other_employee_leave
):
    employee_id = test_users["employee2"]

    response = client.get(
        f"/api/leaves?employee_id={employee_id}",
        headers=auth_headers(admin_token)
    )

    assert response.status_code == 200

    leaves = response.get_json()["data"]

    assert len(leaves) == 1
    assert leaves[0]["id"] == other_employee_leave
    assert leaves[0]["employee_id"] == employee_id


def test_filter_by_overlapping_date_range(
    client, admin_token, auth_headers,
    pending_leave, other_employee_leave, approved_leave
):
    response = client.get(
        "/api/leaves?start_date=2027-01-11"
        "&end_date=2027-01-15",
        headers=auth_headers(admin_token)
    )

    assert response.status_code == 200

    leave_ids = {
        leave["id"]
        for leave in response.get_json()["data"]
    }

    assert leave_ids == {
        pending_leave,
        other_employee_leave
    }


@pytest.mark.parametrize(
    "query",
    [
        "status=Invalid",
        "employee_id=abc",
        "employee_id=-1",
        "start_date=invalid",
        "start_date=2027-02-01&end_date=2027-01-01",
        "status=Pending&status=Approved",
        "unknown_filter=value"
    ]
)
def test_invalid_filters(
    client, admin_token, auth_headers, query
):
    response = client.get(
        f"/api/leaves?{query}",
        headers=auth_headers(admin_token)
    )

    assert response.status_code == 400
    assert response.get_json()["success"] is False