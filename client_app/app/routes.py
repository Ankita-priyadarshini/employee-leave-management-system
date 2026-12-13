from functools import wraps

from flask import (
    Blueprint,
    current_app,
    jsonify,
    redirect,
    render_template,
    request,
    session,
    url_for
)

from .services.api_service import call_api


client_bp = Blueprint("client", __name__)


def login_required(view):
    @wraps(view)
    def wrapper(*args, **kwargs):
        if not session.get("access_token"):
            if request.path.startswith("/ajax/"):
                return jsonify({
                    "success": False,
                    "message": "Please log in again."
                }), 401

            return redirect(
                url_for("client.login_page")
            )

        return view(*args, **kwargs)

    return wrapper


@client_bp.get("/")
def index():
    if session.get("access_token"):
        return redirect(
            url_for("client.dashboard")
        )

    return redirect(
        url_for("client.login_page")
    )


@client_bp.get("/login")
def login_page():
    if session.get("access_token"):
        return redirect(
            url_for("client.dashboard")
        )

    return render_template("login.html")


@client_bp.post("/ajax/login")
def login():
    payload = request.get_json(silent=True)

    if not isinstance(payload, dict):
        return jsonify({
            "success": False,
            "message": "Invalid login request."
        }), 400

    result, status = call_api(
        "POST",
        "/api/auth/login",
        payload=payload,
        authenticated=False
    )

    if status != 200:
        current_app.logger.warning(
            "event=login_failed status=%s",
            status
        )

        return jsonify(result), status

    data = result["data"]
    user = data["user"]

    session.clear()

    session["access_token"] = data["access_token"]

    session["user"] = {
        "id": user["id"],
        "full_name": user["full_name"],
        "email": user["email"],
        "role": user["role"]
    }

    session.permanent = True

    current_app.session_interface.regenerate(session)

    current_app.logger.info(
        "event=login_success actor_id=%s role=%s",
        user["id"],
        user["role"]
    )

    return jsonify({
        "success": True,
        "message": "Login successful.",
        "redirect": url_for("client.dashboard")
    }), 200


@client_bp.get("/dashboard")
@login_required
def dashboard():
    result, status = call_api(
        "GET",
        "/api/auth/me"
    )

    if status == 401:
        return redirect(
            url_for("client.login_page")
        )

    if status != 200:
        return jsonify(result), status

    session["user"] = result["data"]

    return render_template(
        "dashboard.html",
        user=session["user"]
    )


@client_bp.post("/ajax/logout")
@login_required
def logout():
    user = session.get("user", {})

    current_app.logger.info(
        "event=logout actor_id=%s",
        user.get("id")
    )

    session.clear()

    return jsonify({
        "success": True,
        "message": "Logged out successfully.",
        "redirect": url_for("client.login_page")
    }), 200


@client_bp.get("/ajax/leaves")
@login_required
def list_leaves():
    result, status = call_api(
        "GET",
        "/api/leaves",
        params=list(
            request.args.items(multi=True)
        )
    )

    return jsonify(result), status


@client_bp.post("/ajax/leaves")
@login_required
def create_leave():
    result, status = call_api(
        "POST",
        "/api/leaves",
        payload=request.get_json(silent=True)
    )

    return jsonify(result), status


@client_bp.get("/ajax/leaves/<int:leave_id>")
@login_required
def get_leave(leave_id):
    result, status = call_api(
        "GET",
        f"/api/leaves/{leave_id}"
    )

    return jsonify(result), status


@client_bp.put("/ajax/leaves/<int:leave_id>")
@login_required
def update_leave(leave_id):
    result, status = call_api(
        "PUT",
        f"/api/leaves/{leave_id}",
        payload=request.get_json(silent=True)
    )

    return jsonify(result), status


@client_bp.delete("/ajax/leaves/<int:leave_id>")
@login_required
def cancel_leave(leave_id):
    result, status = call_api(
        "DELETE",
        f"/api/leaves/{leave_id}"
    )

    return jsonify(result), status


@client_bp.patch("/ajax/leaves/<int:leave_id>/decision")
@login_required
def decide_leave(leave_id):
    result, status = call_api(
        "PATCH",
        f"/api/leaves/{leave_id}/decision",
        payload=request.get_json(silent=True)
    )

    return jsonify(result), status