from sqlalchemy import select, update, delete
from sqlalchemy.orm import joinedload

from ..extensions import db
from ..models import LeaveRequest


def list_leaves(employee, filters):
    statement = select(LeaveRequest).options(
        joinedload(LeaveRequest.employee)
    )

    if employee.role == "Employee":
        statement = statement.where(
            LeaveRequest.employee_id == employee.id
        )

    if "status" in filters:
        statement = statement.where(
            LeaveRequest.status == filters["status"]
        )

    if "employee_id" in filters:
        statement = statement.where(
            LeaveRequest.employee_id == filters["employee_id"]
        )

    if "start_date" in filters:
        statement = statement.where(
            LeaveRequest.end_date >= filters["start_date"]
        )

    if "end_date" in filters:
        statement = statement.where(
            LeaveRequest.start_date <= filters["end_date"]
        )

    statement = statement.order_by(
        LeaveRequest.created_at.desc(),
        LeaveRequest.id.desc()
    )

    return db.session.scalars(statement).all()


def get_leave(leave_id):
    return db.session.get(LeaveRequest, leave_id)


def create_leave(employee_id, data):
    leave = LeaveRequest(
        employee_id=employee_id,
        leave_type=data["leave_type"],
        start_date=data["start_date"],
        end_date=data["end_date"],
        reason=data["reason"],
        status="Pending"
    )

    db.session.add(leave)
    db.session.commit()

    return leave


def update_leave(leave_id, employee_id, data):
    statement = (
        update(LeaveRequest)
        .where(
            LeaveRequest.id == leave_id,
            LeaveRequest.employee_id == employee_id,
            LeaveRequest.status == "Pending"
        )
        .values(**data)
    )

    result = db.session.execute(statement)

    if result.rowcount != 1:
        db.session.rollback()
        return None

    db.session.commit()

    return get_leave(leave_id)


def cancel_leave(leave_id, employee_id):
    statement = delete(LeaveRequest).where(
        LeaveRequest.id == leave_id,
        LeaveRequest.employee_id == employee_id,
        LeaveRequest.status == "Pending"
    )

    result = db.session.execute(statement)

    if result.rowcount != 1:
        db.session.rollback()
        return False

    db.session.commit()

    return True


def decide_leave(leave_id, data):
    statement = (
        update(LeaveRequest)
        .where(
            LeaveRequest.id == leave_id,
            LeaveRequest.status == "Pending"
        )
        .values(
            status=data["status"],
            admin_comment=data["admin_comment"]
        )
    )

    result = db.session.execute(statement)

    if result.rowcount != 1:
        db.session.rollback()
        return None

    db.session.commit()

    return get_leave(leave_id)