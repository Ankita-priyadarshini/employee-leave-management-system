import re
from datetime import date


LEAVE_TYPES = ("Casual", "Sick", "Annual", "Other")

LEAVE_STATUSES = ("Pending", "Approved", "Rejected")

EMPLOYEE_LEAVE_FIELDS = {
    "leave_type",
    "start_date",
    "end_date",
    "reason"
}


def parse_date(value):
    if not isinstance(value, str):
        raise ValueError("Date must be a string.")

    if not re.fullmatch(r"\d{4}-\d{2}-\d{2}", value):
        raise ValueError("Date must use YYYY-MM-DD format.")

    return date.fromisoformat(value)


def validate_leave_payload(payload):
    errors = {}
    cleaned = {}

    if not isinstance(payload, dict):
        return {}, {
            "body": "A valid JSON object is required."
        }

    unexpected_fields = set(payload) - EMPLOYEE_LEAVE_FIELDS

    if unexpected_fields:
        errors["fields"] = (
            "Unsupported fields: "
            + ", ".join(sorted(unexpected_fields))
        )

    leave_type = payload.get("leave_type")

    if (
        not isinstance(leave_type, str)
        or leave_type.strip() not in LEAVE_TYPES
    ):
        errors["leave_type"] = (
            "Leave type must be Casual, Sick, Annual or Other."
        )
    else:
        cleaned["leave_type"] = leave_type.strip()

    for field in ("start_date", "end_date"):
        try:
            cleaned[field] = parse_date(payload.get(field))

        except (ValueError, TypeError):
            errors[field] = (
                "Enter a valid date in YYYY-MM-DD format."
            )

    if (
        "start_date" in cleaned
        and "end_date" in cleaned
        and cleaned["start_date"] > cleaned["end_date"]
    ):
        errors["end_date"] = (
            "End date must be on or after start date."
        )

    reason = payload.get("reason")

    if (
        not isinstance(reason, str)
        or not reason.strip()
        or len(reason.strip()) > 1000
    ):
        errors["reason"] = (
            "Reason must contain 1 to 1000 characters."
        )
    else:
        cleaned["reason"] = reason.strip()

    return cleaned, errors


def validate_decision_payload(payload):
    errors = {}
    cleaned = {}

    if not isinstance(payload, dict):
        return {}, {
            "body": "A valid JSON object is required."
        }

    unexpected_fields = set(payload) - {
        "status",
        "admin_comment"
    }

    if unexpected_fields:
        errors["fields"] = (
            "Unsupported fields: "
            + ", ".join(sorted(unexpected_fields))
        )

    status = payload.get("status")

    if status not in ("Approved", "Rejected"):
        errors["status"] = (
            "Status must be Approved or Rejected."
        )
    else:
        cleaned["status"] = status

    comment = payload.get("admin_comment")

    if comment is None:
        cleaned["admin_comment"] = None

    elif not isinstance(comment, str):
        errors["admin_comment"] = (
            "Admin comment must be a string."
        )

    elif len(comment.strip()) > 1000:
        errors["admin_comment"] = (
            "Admin comment cannot exceed 1000 characters."
        )

    else:
        cleaned["admin_comment"] = comment.strip() or None

    return cleaned, errors


def validate_leave_filters(args, role):
    errors = {}
    filters = {}

    allowed_fields = {
        "status",
        "employee_id",
        "start_date",
        "end_date"
    }

    unexpected_fields = set(args.keys()) - allowed_fields

    if unexpected_fields:
        errors["filters"] = (
            "Unsupported filters: "
            + ", ".join(sorted(unexpected_fields))
        )

    for field in args.keys():
        if len(args.getlist(field)) > 1:
            errors[field] = "Provide only one value."

    if "status" in args:
        status = args.get("status")

        if status not in LEAVE_STATUSES:
            errors["status"] = "Invalid leave status."
        else:
            filters["status"] = status

    if "employee_id" in args:
        if role != "Admin":
            errors["employee_id"] = (
                "Employee filtering is available only to Admin."
            )
        else:
            try:
                employee_id = int(args.get("employee_id"))

                if not 1 <= employee_id <= 2147483647:
                    raise ValueError

                filters["employee_id"] = employee_id

            except (ValueError, TypeError):
                errors["employee_id"] = (
                    "Employee ID must be a valid positive integer."
                )

    for field in ("start_date", "end_date"):
        if field in args:
            try:
                filters[field] = parse_date(args.get(field))

            except (ValueError, TypeError):
                errors[field] = (
                    "Enter a valid date in YYYY-MM-DD format."
                )

    if (
        "start_date" in filters
        and "end_date" in filters
        and filters["start_date"] > filters["end_date"]
    ):
        errors["end_date"] = (
            "End date must be on or after start date."
        )

    return filters, errors