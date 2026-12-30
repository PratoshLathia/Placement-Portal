from flask import Blueprint, abort, flash, redirect, render_template, request, session, url_for
from sqlalchemy.exc import IntegrityError
from werkzeug.security import generate_password_hash, check_password_hash

from models import db, User
from utils import account_access_error, find_user_by_email, form_text, valid_email, valid_password


auth_bp = Blueprint("auth", __name__)


@auth_bp.route('/')
def index():
    return render_template('index.html')


@auth_bp.route("/register", methods=["GET", "POST"])
def register():

    # GET shows the form; POST validates and creates the requested account.
    if request.method == "POST":
        name = form_text("name", 100)
        email = form_text("email", 120).lower()
        password = request.form.get("password", "")
        role = request.form.get("role")

        # Public registration must never allow someone to create an administrator.
        if role not in ("student", "company"):
            abort(400, description="Invalid registration role.")

        if not valid_email(email):
            abort(400, description="Enter a valid email address.")

        if not valid_password(password):
            abort(400, description="Password must contain 8 to 128 characters.")

        if find_user_by_email(email):
            flash("Email already registered.", "danger")

            return render_template("register.html"), 400

        # Hash the password; company accounts need approval before they can log in.
        user = User(
            name=name, email=email, password=generate_password_hash(password),
            role=role, is_approved=(role == "student")
        )
        db.session.add(user)

        try:
            db.session.commit()
        # The unique email constraint also protects against simultaneous registrations.
        except IntegrityError:
            db.session.rollback()

            flash("Email already registered.", "danger")

            return render_template("register.html"), 400

        if role == "company":
            flash("Registration successful. Your company is awaiting admin approval.", "success")
        else:
            flash("Registration successful. Please log in.", "success")

        return redirect(url_for("auth.login"))

    return render_template("register.html")


@auth_bp.route("/login", methods=["GET", "POST"])
def login():

    if request.method == "POST":
        # Discard an earlier login session before checking the new credentials.
        session.clear()
        email = request.form.get("email", "").strip().lower()
        password = request.form.get("password", "")
        user = find_user_by_email(email)

        # Compare the password with its stored hash rather than storing plain text.
        if not user or len(password) > 128 or not check_password_hash(user.password, password):
            flash("Invalid email or password.", "danger")

            return render_template("login.html"), 401

        # Check account activity and company approval before starting a session.
        access_error = account_access_error(user)

        if access_error:
            flash(access_error, "danger")

            return render_template("login.html"), 403

        # Save the user ID and role so the next request can find the logged-in user.
        session["user_id"] = user.id
        session["role"] = user.role
        flash("Login successful.", "success")

        return redirect(url_for(f"{user.role}.{user.role}_dashboard"))

    return render_template("login.html")


@auth_bp.route("/logout", methods=["POST"])
def logout():

    session.clear()
    flash("You have been logged out.", "success")

    return redirect(url_for("auth.login"))
