from datetime import datetime

from flask import (
    render_template,
    redirect,
    url_for,
    request,
    flash
)

from flask_login import (
    login_required,
    current_user
)

from app.main import main
from app.decorators import role_required
from app.extensions import db
from app.models import User, Visitor, VisitLog


# ==================================================
# HOME
# ==================================================

@main.route("/")
def home():
    return redirect(
        url_for("auth.login")
    )


# ==================================================
# DASHBOARD REDIRECT
# ==================================================

@main.route("/dashboard")
@login_required
def dashboard():

    if current_user.role == "admin":
        return redirect(
            url_for("main.admin_dashboard")
        )

    elif current_user.role == "receptionist":
        return redirect(
            url_for("main.receptionist_dashboard")
        )

    elif current_user.role == "host":
        return redirect(
            url_for("main.host_dashboard")
        )

    return "Unknown user role", 403


# ==================================================
# ADMIN DASHBOARD
# ==================================================

@main.route("/admin")
@login_required
@role_required("admin")
def admin_dashboard():

    visitors = Visitor.query.order_by(
        Visitor.created_at.desc()
    ).all()

    users_list = User.query.order_by(
        User.created_at.desc()
    ).all()

    logs = VisitLog.query.order_by(
        VisitLog.timestamp.desc()
    ).all()

    return render_template(
        "admin_dashboard.html",
        visitors=visitors,
        users=users_list,
        logs=logs
    )


# ==================================================
# RECEPTIONIST DASHBOARD
# ==================================================

@main.route("/receptionist")
@login_required
@role_required("receptionist")
def receptionist_dashboard():

    visitors = Visitor.query.order_by(
        Visitor.created_at.desc()
    ).all()

    return render_template(
        "receptionist_dashboard.html",
        visitors=visitors
    )


# ==================================================
# HOST DASHBOARD
# ==================================================

@main.route("/host")
@login_required
@role_required("host")
def host_dashboard():

    visitors = Visitor.query.filter_by(
        host_id=current_user.id
    ).order_by(
        Visitor.created_at.desc()
    ).all()

    return render_template(
        "host_dashboard.html",
        visitors=visitors
    )


# ==================================================
# ADD VISITOR
# ==================================================

@main.route(
    "/visitor/add",
    methods=["GET", "POST"]
)
@login_required
@role_required(
    "admin",
    "receptionist"
)
def add_visitor():

    hosts = User.query.filter_by(
        role="host"
    ).order_by(
        User.name
    ).all()

    if request.method == "POST":

        name = request.form.get(
            "name",
            ""
        ).strip()

        email = request.form.get(
            "email",
            ""
        ).strip().lower()

        phone = request.form.get(
            "phone",
            ""
        ).strip()

        purpose = request.form.get(
            "purpose",
            ""
        ).strip()

        host_id = request.form.get(
            "host_id",
            type=int
        )

        if not name:

            flash(
                "Visitor name is required."
            )

            return render_template(
                "add_visitor.html",
                hosts=hosts
            )

        if not purpose:

            flash(
                "Purpose of visit is required."
            )

            return render_template(
                "add_visitor.html",
                hosts=hosts
            )

        host = db.session.get(
            User,
            host_id
        )

        if not host or host.role != "host":

            flash(
                "Please select a valid host."
            )

            return render_template(
                "add_visitor.html",
                hosts=hosts
            )

        visitor = Visitor(
            name=name,
            email=email,
            phone=phone,
            purpose=purpose,
            host_id=host.id,
            status="pending"
        )

        db.session.add(visitor)
        db.session.commit()

        log = VisitLog(
            visitor_id=visitor.id,
            user_id=current_user.id,
            action="Visitor registered"
        )

        db.session.add(log)
        db.session.commit()

        flash(
            "Visitor added successfully."
        )

        return redirect(
            url_for("main.dashboard")
        )

    return render_template(
        "add_visitor.html",
        hosts=hosts
    )


# ==================================================
# HOST APPROVE VISITOR
# ==================================================

@main.route(
    "/visitor/<int:visitor_id>/approve",
    methods=["POST"]
)
@login_required
@role_required("host")
def approve_visitor(visitor_id):

    visitor = db.get_or_404(
        Visitor,
        visitor_id
    )

    if visitor.host_id != current_user.id:

        return "You cannot manage this visitor.", 403

    if visitor.status != "pending":

        flash(
            "Visitor has already been processed."
        )

        return redirect(
            url_for("main.host_dashboard")
        )

    visitor.status = "approved"

    db.session.commit()

    log = VisitLog(
        visitor_id=visitor.id,
        user_id=current_user.id,
        action="Visit approved"
    )

    db.session.add(log)
    db.session.commit()

    flash(
        "Visitor approved successfully."
    )

    return redirect(
        url_for("main.host_dashboard")
    )


# ==================================================
# HOST DENY VISITOR
# ==================================================

@main.route(
    "/visitor/<int:visitor_id>/deny",
    methods=["POST"]
)
@login_required
@role_required("host")
def deny_visitor(visitor_id):

    visitor = db.get_or_404(
        Visitor,
        visitor_id
    )

    if visitor.host_id != current_user.id:

        return "You cannot manage this visitor.", 403

    if visitor.status != "pending":

        flash(
            "Visitor has already been processed."
        )

        return redirect(
            url_for("main.host_dashboard")
        )

    visitor.status = "denied"

    db.session.commit()

    log = VisitLog(
        visitor_id=visitor.id,
        user_id=current_user.id,
        action="Visit denied"
    )

    db.session.add(log)
    db.session.commit()

    flash(
        "Visitor denied."
    )

    return redirect(
        url_for("main.host_dashboard")
    )


# ==================================================
# CHECK IN / OUT PAGE
# ==================================================

@main.route("/check-in-out")
@login_required
@role_required(
    "admin",
    "receptionist"
)
def check_in_out():

    visitors = Visitor.query.order_by(
        Visitor.created_at.desc()
    ).all()

    return render_template(
        "check_in_out.html",
        visitors=visitors
    )


# ==================================================
# CHECK IN
# ==================================================

@main.route(
    "/visitor/<int:visitor_id>/check-in",
    methods=["POST"]
)
@login_required
@role_required(
    "admin",
    "receptionist"
)
def check_in(visitor_id):

    visitor = db.get_or_404(
        Visitor,
        visitor_id
    )

    if visitor.status != "approved":

        flash(
            "Visitor must be approved before check-in."
        )

        return redirect(
            url_for("main.check_in_out")
        )

    visitor.status = "checked_in"

    visitor.check_in_time = datetime.now()

    db.session.commit()

    log = VisitLog(
        visitor_id=visitor.id,
        user_id=current_user.id,
        action="Visitor checked in"
    )

    db.session.add(log)
    db.session.commit()

    flash(
        "Visitor checked in successfully."
    )

    return redirect(
        url_for("main.check_in_out")
    )


# ==================================================
# CHECK OUT
# ==================================================

@main.route(
    "/visitor/<int:visitor_id>/check-out",
    methods=["POST"]
)
@login_required
@role_required(
    "admin",
    "receptionist"
)
def check_out(visitor_id):

    visitor = db.get_or_404(
        Visitor,
        visitor_id
    )

    if visitor.status != "checked_in":

        flash(
            "Visitor must be checked in first."
        )

        return redirect(
            url_for("main.check_in_out")
        )

    visitor.status = "checked_out"

    visitor.check_out_time = datetime.now()

    db.session.commit()

    log = VisitLog(
        visitor_id=visitor.id,
        user_id=current_user.id,
        action="Visitor checked out"
    )

    db.session.add(log)
    db.session.commit()

    flash(
        "Visitor checked out successfully."
    )

    return redirect(
        url_for("main.check_in_out")
    )


# ==================================================
# VISITOR BADGE
# ==================================================

@main.route(
    "/visitor/<int:visitor_id>/badge"
)
@login_required
@role_required(
    "admin",
    "receptionist"
)
def visitor_badge(visitor_id):

    visitor = db.get_or_404(
        Visitor,
        visitor_id
    )

    return render_template(
        "badge.html",
        visitor=visitor
    )


# ==================================================
# VISIT LOGS
# ==================================================

@main.route("/visit-logs")
@login_required
@role_required(
    "admin",
    "receptionist"
)
def visit_logs():

    logs = VisitLog.query.order_by(
        VisitLog.timestamp.desc()
    ).all()

    return render_template(
        "visit_logs.html",
        logs=logs
    )


# ==================================================
# USERS
# ==================================================

@main.route("/users")
@login_required
@role_required("admin")
def users():

    users_list = User.query.order_by(
        User.created_at.desc()
    ).all()

    return render_template(
        "users.html",
        users=users_list
    )


# ==================================================
# CHANGE USER ROLE
# ==================================================

@main.route(
    "/user/<int:user_id>/role",
    methods=["POST"]
)
@login_required
@role_required("admin")
def update_role(user_id):

    user = db.get_or_404(
        User,
        user_id
    )

    new_role = request.form.get(
        "role"
    )

    allowed_roles = [
        "admin",
        "receptionist",
        "host"
    ]

    if new_role not in allowed_roles:

        flash(
            "Invalid role."
        )

        return redirect(
            url_for("main.users")
        )

    if user.id == current_user.id:

        flash(
            "You cannot change your own role."
        )

        return redirect(
            url_for("main.users")
        )

    user.role = new_role

    db.session.commit()

    flash(
        "User role updated successfully."
    )

    return redirect(
        url_for("main.users")
    )


# ==================================================
# REPORTS
# ==================================================

@main.route("/reports")
@login_required
@role_required("admin")
def reports():

    visitors = Visitor.query.order_by(
        Visitor.created_at.desc()
    ).all()

    total_visitors = len(visitors)

    pending_count = len([
        visitor
        for visitor in visitors
        if visitor.status == "pending"
    ])

    approved_count = len([
        visitor
        for visitor in visitors
        if visitor.status == "approved"
    ])

    checked_in_count = len([
        visitor
        for visitor in visitors
        if visitor.status == "checked_in"
    ])

    checked_out_count = len([
        visitor
        for visitor in visitors
        if visitor.status == "checked_out"
    ])

    denied_count = len([
        visitor
        for visitor in visitors
        if visitor.status == "denied"
    ])

    return render_template(
        "reports.html",
        visitors=visitors,
        total_visitors=total_visitors,
        pending_count=pending_count,
        approved_count=approved_count,
        checked_in_count=checked_in_count,
        checked_out_count=checked_out_count,
        denied_count=denied_count
    )