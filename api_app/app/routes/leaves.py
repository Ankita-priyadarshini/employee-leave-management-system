from flask import Blueprint, request, g, current_app

from ..services import leave_service

from ..services.cache_service import (
    get_cached_leaves,
    invalidate_leave_cache
)

from ..utils.security import (
    authenticated_user_required,
    roles_required
)

from ..utils.responses import (
    success_response,
    error_response
)

from ..utils.validators import (
    validate_leave_payload,
    validate_decision_payload,
    validate_leave_filters
)


leaves_bp = Blueprint(
    "leaves",
    __name__,
    url_prefix="/api/leaves"
)


def get_accessible_leave(leave_id):
    if not 1 <= leave_id <= 2147483647:
        return None

    leave = leave_service.get_leave(leave_id)

    if leave is None:
        return None

    employee = g.current_employee

    if (
        employee.role != "Admin"
        and leave.employee_id != employee.id
    ):
        current_app.logger.warning(
            "event=ownership_denied actor_id=%s request_id=%s",
            employee.id,
            leave_id
        )

        return None

    return leave


def log_leave_event(event, leave_id):
    current_app.logger.info(
        "event=%s actor_id=%s request_id=%s",
        event,
        g.current_employee.id,
        leave_id
    )


def log_business_rule_denial(leave_id, action):
    current_app.logger.warning(
        "event=business_rule_denied "
        "actor_id=%s request_id=%s "
        "action=%s reason=not_pending",
        g.current_employee.id,
        leave_id,
        action
    )

@leaves_bp.get("")
@authenticated_user_required
def list_leave_requests():
    employee = g.current_employee

    filters, errors = validate_leave_filters(
        request.args,
        employee.role
    )

    if errors:
        return error_response(
            "Invalid filters.",
            400,
            errors
        )

    data, cache_status = get_cached_leaves(
        employee,
        filters
    )

    response, status_code = success_response(
        data=data
    )

    response.headers["X-Cache"] = cache_status
    response.headers["Cache-Control"] = "no-store"

    return response, status_code

@leaves_bp.post("")
@roles_required("Employee")
def create_leave_request():
    payload = request.get_json(silent=True)

    data, errors = validate_leave_payload(payload)

    if errors:
        return error_response(
            "Validation failed.",
            400,
            errors
        )

    leave = leave_service.create_leave(
        g.current_employee.id,
        data
    )

    invalidate_leave_cache()

    log_leave_event("leave_created", leave.id)

    response, status_code = success_response(
        data=leave.to_dict(),
        message="Leave request created successfully.",
        status_code=201
    )

    response.headers["Location"] = (
        f"/api/leaves/{leave.id}"
    )

    return response, status_code


@leaves_bp.get("/<int:leave_id>")
@authenticated_user_required
def get_leave_request(leave_id):
    leave = get_accessible_leave(leave_id)

    if leave is None:
        return error_response(
            "Leave request not found.",
            404
        )

    return success_response(
        data=leave.to_dict()
    )


@leaves_bp.put("/<int:leave_id>")
@roles_required("Employee")
def update_leave_request(leave_id):
    leave = get_accessible_leave(leave_id)

    if leave is None:
        return error_response(
            "Leave request not found.",
            404
        )

    if leave.status != "Pending":
        log_business_rule_denial(
            leave_id,
            "update"
        )

        return error_response(
            "Only Pending requests can be edited.",
            400
        )

    payload = request.get_json(silent=True)

    data, errors = validate_leave_payload(payload)

    if errors:
        return error_response(
            "Validation failed.",
            400,
            errors
        )

    updated_leave = leave_service.update_leave(
        leave_id,
        g.current_employee.id,
        data
    )

    if updated_leave is None:
        return error_response(
            "The request is no longer available for editing.",
            400
        )

    invalidate_leave_cache()
    
    log_leave_event("leave_updated", leave_id)

    return success_response(
        data=updated_leave.to_dict(),
        message="Leave request updated successfully."
    )


@leaves_bp.delete("/<int:leave_id>")
@roles_required("Employee")
def cancel_leave_request(leave_id):
    leave = get_accessible_leave(leave_id)

    if leave is None:
        return error_response(
            "Leave request not found.",
            404
        )

    if leave.status != "Pending":
        log_business_rule_denial(
            leave_id,
            "cancel"
        )

        return error_response(
            "Only Pending requests can be cancelled.",
            400
        )

    cancelled = leave_service.cancel_leave(
        leave_id,
        g.current_employee.id
    )

    if not cancelled:
        return error_response(
            "The request is no longer available for cancellation.",
            400
        )

    invalidate_leave_cache()

    log_leave_event("leave_cancelled", leave_id)

    return success_response(
        data={"id": leave_id},
        message="Leave request cancelled successfully."
    )


@leaves_bp.patch("/<int:leave_id>/decision")
@roles_required("Admin")
def decide_leave_request(leave_id):
    leave = get_accessible_leave(leave_id)

    if leave is None:
        return error_response(
            "Leave request not found.",
            404
        )

    if leave.status != "Pending":
        log_business_rule_denial(
            leave_id,
            "decision"
        )

        return error_response(
            "Only Pending requests can be approved or rejected.",
            400
        )

    payload = request.get_json(silent=True)

    data, errors = validate_decision_payload(payload)

    if errors:
        return error_response(
            "Validation failed.",
            400,
            errors
        )

    updated_leave = leave_service.decide_leave(
        leave_id,
        data
    )

    if updated_leave is None:
        return error_response(
            "The request has already been processed or removed.",
            400
        )

    invalidate_leave_cache()

    log_leave_event(
        f"leave_{data['status'].lower()}",
        leave_id
    )

    return success_response(
        data=updated_leave.to_dict(),
        message=(
            f"Leave request {data['status'].lower()} successfully."
        )
    )