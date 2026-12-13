import pytest


def get_leaves(client, headers, query=""):
    response = client.get(
        f"/api/leaves{query}",
        headers=headers
    )

    assert response.status_code == 200
    assert response.headers["Cache-Control"] == "no-store"

    return response


def test_leave_list_cache_hit(
    client, employee_token,
    auth_headers, pending_leave
):
    headers = auth_headers(employee_token)

    first = get_leaves(client, headers)
    second = get_leaves(client, headers)

    assert first.headers["X-Cache"] == "MISS"
    assert second.headers["X-Cache"] == "HIT"

    assert first.get_json() == second.get_json()


def test_empty_list_is_cached(
    client, employee_token, auth_headers
):
    headers = auth_headers(employee_token)

    first = get_leaves(client, headers)
    second = get_leaves(client, headers)

    assert first.headers["X-Cache"] == "MISS"
    assert second.headers["X-Cache"] == "HIT"

    assert second.get_json()["data"] == []


def test_employee_cache_isolation(
    client, employee_token, employee2_token,
    auth_headers, pending_leave, other_employee_leave
):
    headers1 = auth_headers(employee_token)
    headers2 = auth_headers(employee2_token)

    first = get_leaves(client, headers1)
    second = get_leaves(client, headers2)

    assert first.headers["X-Cache"] == "MISS"
    assert second.headers["X-Cache"] == "MISS"

    assert {
        leave["id"]
        for leave in first.get_json()["data"]
    } == {pending_leave}

    assert {
        leave["id"]
        for leave in second.get_json()["data"]
    } == {other_employee_leave}

    repeated = get_leaves(client, headers1)

    assert repeated.headers["X-Cache"] == "HIT"
    assert repeated.get_json() == first.get_json()


def test_admin_and_employee_cache_isolation(
    client, admin_token, employee_token,
    auth_headers, pending_leave, other_employee_leave
):
    admin_response = get_leaves(
        client,
        auth_headers(admin_token)
    )

    employee_response = get_leaves(
        client,
        auth_headers(employee_token)
    )

    assert admin_response.headers["X-Cache"] == "MISS"
    assert employee_response.headers["X-Cache"] == "MISS"

    assert len(admin_response.get_json()["data"]) == 2
    assert len(employee_response.get_json()["data"]) == 1

    assert (
        employee_response.get_json()["data"][0]["id"]
        == pending_leave
    )


def test_filter_specific_cache_keys(
    client, admin_token, auth_headers,
    pending_leave, approved_leave
):
    headers = auth_headers(admin_token)

    pending = get_leaves(
        client, headers, "?status=Pending"
    )

    approved = get_leaves(
        client, headers, "?status=Approved"
    )

    assert pending.headers["X-Cache"] == "MISS"
    assert approved.headers["X-Cache"] == "MISS"

    assert pending.get_json()["data"][0]["id"] == pending_leave
    assert approved.get_json()["data"][0]["id"] == approved_leave

    repeated = get_leaves(
        client, headers, "?status=Pending"
    )

    assert repeated.headers["X-Cache"] == "HIT"


def test_filter_order_does_not_change_cache_key(
    client, admin_token, auth_headers,
    test_users, pending_leave
):
    headers = auth_headers(admin_token)
    employee_id = test_users["employee1"]

    first = get_leaves(
        client,
        headers,
        f"?status=Pending&employee_id={employee_id}"
    )

    second = get_leaves(
        client,
        headers,
        f"?employee_id={employee_id}&status=Pending"
    )

    assert first.headers["X-Cache"] == "MISS"
    assert second.headers["X-Cache"] == "HIT"

    assert first.get_json() == second.get_json()


def test_cache_invalidated_after_create(
    client, employee_token, admin_token,
    auth_headers, valid_leave_payload
):
    employee_headers = auth_headers(employee_token)
    admin_headers = auth_headers(admin_token)

    assert get_leaves(
        client, employee_headers
    ).get_json()["data"] == []

    assert get_leaves(
        client, admin_headers
    ).get_json()["data"] == []

    created = client.post(
        "/api/leaves",
        json=valid_leave_payload,
        headers=employee_headers
    )

    assert created.status_code == 201

    leave_id = created.get_json()["data"]["id"]

    for headers in (employee_headers, admin_headers):
        refreshed = get_leaves(client, headers)

        assert refreshed.headers["X-Cache"] == "MISS"

        assert {
            leave["id"]
            for leave in refreshed.get_json()["data"]
        } == {leave_id}


def test_cache_invalidated_after_update(
    client, employee_token, auth_headers,
    pending_leave, valid_leave_payload
):
    headers = auth_headers(employee_token)

    get_leaves(client, headers)

    valid_leave_payload["reason"] = "Updated reason"

    updated = client.put(
        f"/api/leaves/{pending_leave}",
        json=valid_leave_payload,
        headers=headers
    )

    assert updated.status_code == 200

    refreshed = get_leaves(client, headers)

    assert refreshed.headers["X-Cache"] == "MISS"

    assert (
        refreshed.get_json()["data"][0]["reason"]
        == "Updated reason"
    )


def test_cache_invalidated_after_cancel(
    client, employee_token,
    auth_headers, pending_leave
):
    headers = auth_headers(employee_token)

    get_leaves(client, headers)

    cancelled = client.delete(
        f"/api/leaves/{pending_leave}",
        headers=headers
    )

    assert cancelled.status_code == 200

    refreshed = get_leaves(client, headers)

    assert refreshed.headers["X-Cache"] == "MISS"
    assert refreshed.get_json()["data"] == []


@pytest.mark.parametrize(
    "status",
    ["Approved", "Rejected"]
)
def test_cache_invalidated_after_admin_decision(
    client, admin_token, employee_token,
    auth_headers, pending_leave, status
):
    employee_headers = auth_headers(employee_token)
    admin_headers = auth_headers(admin_token)

    get_leaves(client, employee_headers)

    get_leaves(
        client, admin_headers, "?status=Pending"
    )

    get_leaves(
        client, admin_headers, f"?status={status}"
    )

    decision = client.patch(
        f"/api/leaves/{pending_leave}/decision",
        json={
            "status": status,
            "admin_comment": "Reviewed"
        },
        headers=admin_headers
    )

    assert decision.status_code == 200

    employee_result = get_leaves(
        client, employee_headers
    )

    assert employee_result.headers["X-Cache"] == "MISS"

    leave = employee_result.get_json()["data"][0]

    assert leave["status"] == status
    assert leave["admin_comment"] == "Reviewed"

    pending_result = get_leaves(
        client, admin_headers, "?status=Pending"
    )

    assert pending_result.headers["X-Cache"] == "MISS"
    assert pending_result.get_json()["data"] == []

    decided_result = get_leaves(
        client, admin_headers, f"?status={status}"
    )

    assert decided_result.headers["X-Cache"] == "MISS"

    assert (
        decided_result.get_json()["data"][0]["id"]
        == pending_leave
    )


def test_failed_mutation_does_not_invalidate_cache(
    client, employee_token, auth_headers,
    valid_leave_payload, pending_leave
):
    headers = auth_headers(employee_token)

    first = get_leaves(client, headers)

    valid_leave_payload["end_date"] = "2027-01-01"

    invalid = client.post(
        "/api/leaves",
        json=valid_leave_payload,
        headers=headers
    )

    assert invalid.status_code == 400

    repeated = get_leaves(client, headers)

    assert repeated.headers["X-Cache"] == "HIT"
    assert repeated.get_json() == first.get_json()


def test_cache_does_not_bypass_authentication(
    client, employee_token,
    auth_headers, pending_leave
):
    get_leaves(
        client,
        auth_headers(employee_token)
    )

    unauthorized = client.get("/api/leaves")

    assert unauthorized.status_code == 401
    assert "X-Cache" not in unauthorized.headers
    assert "data" not in unauthorized.get_json()


def test_authentication_endpoints_are_not_cached(
    client, employee_token, auth_headers
):
    login = client.post(
        "/api/auth/login",
        json={
            "email": "employee1@example.com",
            "password": "TestPassword123!"
        }
    )

    assert login.status_code == 200
    assert "X-Cache" not in login.headers
    assert login.headers["Cache-Control"] == "no-store"

    current_user = client.get(
        "/api/auth/me",
        headers=auth_headers(employee_token)
    )

    assert current_user.status_code == 200
    assert "X-Cache" not in current_user.headers
    assert current_user.headers["Cache-Control"] == "no-store"