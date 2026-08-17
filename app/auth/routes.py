from flask import (
    render_template,
    request,
    redirect,
    url_for,
    flash,
    session,
    current_app
)

from flask_login import (
    login_user,
    logout_user,
    login_required,
    current_user
)

from itsdangerous import (
    URLSafeTimedSerializer,
    BadSignature,
    SignatureExpired
)

from app.auth import auth
from app.extensions import db
from app.models import User


# ==================================================
# LOGIN
# ==================================================

@auth.route(
    "/login",
    methods=["GET", "POST"]
)
def login():

    if request.method == "GET":

        if current_user.is_authenticated:
            logout_user()

        session.clear()


    if request.method == "POST":

        email = request.form.get(
            "email",
            ""
        ).strip().lower()

        password = request.form.get(
            "password",
            ""
        )


        user = User.query.filter_by(
            email=email
        ).first()


        if user and user.check_password(password):

            login_user(user)

            session.permanent = True

            return redirect(
                url_for("main.dashboard")
            )


        flash(
            "Incorrect email or password."
        )


    return render_template(
        "login.html"
    )


# ==================================================
# LOGOUT
# ==================================================

@auth.route("/logout")
@login_required
def logout():

    logout_user()

    session.clear()

    return redirect(
        url_for("auth.login")
    )


# ==================================================
# FORGOT PASSWORD
# ==================================================

@auth.route(
    "/forgot-password",
    methods=["GET", "POST"]
)
def forgot_password():

    reset_link = None


    if request.method == "POST":

        email = request.form.get(
            "email",
            ""
        ).strip().lower()


        user = User.query.filter_by(
            email=email
        ).first()


        if user:

            serializer = URLSafeTimedSerializer(
                current_app.config[
                    "SECRET_KEY"
                ]
            )


            token = serializer.dumps(
                user.email,
                salt="password-reset"
            )


            reset_link = url_for(
                "auth.reset_password",
                token=token,
                _external=True
            )


            flash(
                "Reset link created."
            )

        else:

            flash(
                "If this account exists, a reset link will be created."
            )


    return render_template(
        "forgot_password.html",
        reset_link=reset_link
    )


# ==================================================
# RESET PASSWORD
# ==================================================

@auth.route(
    "/reset-password/<token>",
    methods=["GET", "POST"]
)
def reset_password(token):

    serializer = URLSafeTimedSerializer(
        current_app.config[
            "SECRET_KEY"
        ]
    )


    try:

        email = serializer.loads(
            token,
            salt="password-reset",
            max_age=1800
        )


    except (
        BadSignature,
        SignatureExpired
    ):

        flash(
            "Reset link is invalid or expired."
        )

        return redirect(
            url_for(
                "auth.forgot_password"
            )
        )


    user = User.query.filter_by(
        email=email
    ).first()


    if not user:

        flash(
            "User account was not found."
        )

        return redirect(
            url_for("auth.login")
        )


    if request.method == "POST":

        password = request.form.get(
            "password",
            ""
        )


        if len(password) < 6:

            flash(
                "Password must contain at least 6 characters."
            )

            return render_template(
                "reset_password.html"
            )


        user.set_password(
            password
        )

        db.session.commit()


        flash(
            "Password changed successfully."
        )


        return redirect(
            url_for("auth.login")
        )


    return render_template(
        "reset_password.html"
    )