from flask import Blueprint, flash, jsonify, redirect, render_template, request, url_for
from flask_login import current_user, login_required, login_user, logout_user
from sqlalchemy.exc import IntegrityError
from werkzeug.security import check_password_hash, generate_password_hash

from capture_where.extensions import db, limiter, login_manager
from capture_where.forms import LoginForm, SignupForm
from capture_where.models import User

bp = Blueprint("auth", __name__)

# Checked when the email is unknown, so response times don't reveal who has an account.
_DUMMY_HASH = generate_password_hash("no such user")


@login_manager.unauthorized_handler
def unauthorized():
    if request.is_json:
        return jsonify(error="Your session has ended. Please log in again."), 401
    flash("Please log in first.", "info")
    return redirect(url_for("auth.login"))


@bp.route("/signup", methods=["GET", "POST"])
@limiter.limit("10 per hour", methods=["POST"])
def signup():
    if current_user.is_authenticated:
        return redirect(url_for("locations.index"))
    form = SignupForm()
    if form.validate_on_submit():
        user = User(email=form.email.data)
        user.set_password(form.password.data)
        db.session.add(user)
        try:
            db.session.commit()
        except IntegrityError:
            db.session.rollback()
            form.email.errors = ["That email has already been taken."]
        else:
            login_user(user)
            flash(f"Account created for {user.email}.", "success")
            return redirect(url_for("locations.index"))
    return render_template("signup.html", form=form)


@bp.route("/login", methods=["GET", "POST"])
@limiter.limit("10 per minute; 50 per hour", methods=["POST"])
def login():
    if current_user.is_authenticated:
        return redirect(url_for("locations.index"))
    form = LoginForm()
    if form.validate_on_submit():
        user = db.session.scalar(db.select(User).filter_by(email=form.email.data))
        if user is None:
            check_password_hash(_DUMMY_HASH, form.password.data)
        elif user.check_password(form.password.data):
            login_user(user)
            flash(f"Welcome back, {user.email}!", "success")
            return redirect(url_for("locations.index"))
        flash("Login unsuccessful. Please check your email and password.", "danger")
    return render_template("login.html", form=form)


@bp.post("/logout")
@login_required
def logout():
    logout_user()
    return redirect(url_for("auth.login"))
