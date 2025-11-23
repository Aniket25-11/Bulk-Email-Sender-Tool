from flask import Blueprint, render_template, request, redirect, url_for, flash
from flask_login import login_user, logout_user, login_required, current_user
from app.models import User
from app import db

bp = Blueprint("auth", __name__)

@bp.route("/login", methods=["GET", "POST"])
def login():
    if request.method == "POST":
        email = request.form.get("email")
        password = request.form.get("password")

        user = User.query.filter_by(email=email).first()

        if not user or not user.check_password(password):
            flash("Invalid email or password", "danger")
            return redirect(url_for("auth.login"))

        login_user(user)
        return redirect(url_for("dashboard.home"))

    return render_template("auth_login.html")


@bp.route("/logout")
@login_required
def logout():
    logout_user()
    return redirect(url_for("auth.login"))


@bp.route("/register", methods=["GET", "POST"])
@login_required
def register():
    # Only admin can create users
    if current_user.role != "admin":
        return "Unauthorized", 403

    if request.method == "POST":
        email = request.form.get("email")
        password = request.form.get("password")

        exists = User.query.filter_by(email=email).first()
        if exists:
            flash("User already exists")
            return redirect(url_for("auth.register"))

        user = User(email=email)
        user.set_password(password)

        db.session.add(user)
        db.session.commit()

        flash("User created successfully")
        return redirect(url_for("auth.register"))

    return render_template("auth_register.html")
