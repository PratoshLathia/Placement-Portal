import os
import re
from datetime import date, datetime, timedelta, timezone
from functools import wraps
from pathlib import Path
from urllib.parse import urlsplit
from uuid import uuid4

from flask import abort, current_app, flash, g, redirect, render_template, request, session, url_for
from pypdf import PdfReader
from werkzeug.utils import secure_filename
from werkzeug.exceptions import Forbidden

from models import db, User, Application, Job, CompanyProfile, StudentProfile


def account_access_error(user):
    """Use the same account checks for login and every protected request."""

    if user is None:
        return "Account not found."

    if not user.is_active:
        return "Your account is blacklisted."

    if user.role not in ("admin", "student", "company"):
        return "Invalid account role."

    if user.role == "company" and not user.is_approved:
        return "Your company is awaiting admin approval."

    return None


def find_user_by_email(email):
    # Normalize email lookup so capitalization and surrounding spaces do not affect login.
    return User.query.filter(db.func.lower(User.email) == email.strip().lower()).first()


def valid_email(email):
    # Check the basic email format and limit its length to fit the database field.
    return len(email) <= 120 and bool(re.fullmatch(r"[^\s@]+@[^\s@]+\.[^\s@]+", email))


def valid_password(password):
    return 8 <= len(password) <= 128


def load_current_user():

    # Flask calls this before each request; g stores the user for that request only.
    g.user = None

    # Reload the user from the database so approval or blacklist changes take effect immediately.
    if session.get("user_id"):
        user = db.session.get(User, session["user_id"])

        if account_access_error(user):
            session.clear()
            flash("Your session is no longer valid. Please log in again.", "warning")
        else:
            g.user = user
            session["role"] = user.role

    # Old versions stored resumes in static/uploads. Never serve those files.
    if request.endpoint == "static":
        filename = request.view_args.get("filename", "")
        legacy_uploads = (Path(current_app.static_folder) / "uploads").resolve()
        requested_file = (Path(current_app.static_folder) / filename).resolve()

        if requested_file == legacy_uploads or legacy_uploads in requested_file.parents:
            abort(404)


def security_headers(response):

    # Set browser security headers to reduce unsafe content handling and framing.
    response.headers["X-Content-Type-Options"] = "nosniff"
    response.headers["X-Frame-Options"] = "DENY"
    response.headers["Referrer-Policy"] = "same-origin"

    # Avoid caching pages that may contain private account information.
    if request.endpoint != "static":
        response.headers["Cache-Control"] = "no-store"

    return response


def role_required(*roles):
    """Check the current database-backed user rather than trusting the session role."""

    def decorator(view):

        # Preserve the original function name so Flask can register the route correctly.
        @wraps(view)
        def wrapped(*args, **kwargs):

            if g.user is None:
                flash("Please log in to continue.", "warning")

                return redirect(url_for("auth.login"))

            if g.user.role not in roles:
                abort(403)

            return view(*args, **kwargs)

        return wrapped

    return decorator


def csrf_error(error):
    return render_template(
        "error.html", code=400,
        message="Invalid or expired form. Go back, refresh the page and try again."
    ), 400


def http_error(error):

    messages = {
        403: "You do not have permission to access this page." if error.description == Forbidden.description else error.description,
        405: "This action must be submitted using the appropriate form.",
        413: f"The upload is too large. The resume limit is {current_app.config['MAX_RESUME_MB']} MB.",
    }
    # Use the original HTTP response to preserve its status code and headers.
    response = error.get_response()
    message = messages.get(error.code, error.description)
    response.set_data(render_template("error.html", code=error.code, message=message))
    response.content_type = "text/html; charset=utf-8"

    return response


def form_text(name, max_length, required=True):

    # Read a form field, remove surrounding spaces and enforce its validation rules.
    value = request.form.get(name, "").strip()
    label = name.replace("_", " ").capitalize()

    if required and not value:
        abort(400, description=f"{label} is required.")

    if len(value) > max_length:
        abort(400, description=f"{label} must be at most {max_length} characters.")

    return value


def valid_website(value):
    try:
        # Allow ordinary HTTP or HTTPS website URLs, not credentials or unsafe schemes.
        parsed = urlsplit(value)

        return (
            parsed.scheme in ("http", "https") and bool(parsed.hostname)
            and parsed.username is None and parsed.password is None
            and not any(char.isspace() or ord(char) < 32 for char in value)
        )
    except ValueError:
        return False


def safe_website(value):
    # Existing databases might contain an unsafe URL from the old version.
    return value if value and valid_website(value) else None


def company_owns_job(job):
    return job.company.user_id == g.user.id


def company_has_student(student_id):
    # Follow the application and job relationships to check this company's access to a student.
    return Application.query.join(Job).join(CompanyProfile).filter(
        Application.student_id == student_id,
        CompanyProfile.user_id == g.user.id,
    ).first() is not None


def available_jobs():
    # Limit job listings to approved, open jobs from active, approved companies.
    return Job.query.join(CompanyProfile).join(User).filter(
        Job.is_approved.is_(True), Job.is_closed.is_(False),
        User.role == "company", User.is_active.is_(True), User.is_approved.is_(True),
    )


def save_resume(file):
    """Validate PDF, store privately under a random filename, and return its key."""

    if not file or not file.filename:
        return None

    original_name = secure_filename(file.filename)

    if Path(original_name).suffix.lower() != ".pdf":
        abort(400, description="Only PDF resumes are accepted.")

    # Measure the uploaded file, then reset the stream before reading it.
    file.stream.seek(0, os.SEEK_END)
    size = file.stream.tell()
    file.stream.seek(0)

    if size > current_app.config["MAX_RESUME_SIZE"]:
        abort(413, description=f"Resumes must be {current_app.config['MAX_RESUME_MB']} MB or smaller.")

    # Check the PDF file signature, not just the extension.
    if file.stream.read(5) != b"%PDF-":
        abort(400, description="Please upload a valid PDF resume.")

    file.stream.seek(0)

    try:
        # Verify that the PDF can be read and is not empty or encrypted.
        reader = PdfReader(file.stream)

        if reader.is_encrypted or len(reader.pages) == 0:
            raise ValueError("Encrypted or empty PDF")
    except Exception:
        abort(400, description="Please upload a readable, unencrypted PDF resume.")

    file.stream.seek(0)

    # Use a randomly generated filename to avoid exposing names or overwriting other resumes.
    folder = Path(current_app.config["UPLOAD_FOLDER"])
    folder.mkdir(parents=True, exist_ok=True, mode=0o700)
    filename = f"{uuid4().hex}.pdf"
    # Exclusive creation prevents an existing file from being overwritten.
    flags = os.O_WRONLY | os.O_CREAT | os.O_EXCL | getattr(os, "O_BINARY", 0)
    descriptor = os.open(folder / filename, flags, 0o600)

    try:
        with os.fdopen(descriptor, "wb") as target:
            file.save(target)
    except OSError:
        delete_private_resume(filename)
        raise

    return filename


def delete_private_resume(filename):
    # Only remove filenames matching the format created by the private upload helper.
    if filename and re.fullmatch(r"[0-9a-f]{32}\.pdf", filename):
        try:
            (Path(current_app.config["UPLOAD_FOLDER"]) / filename).unlink(missing_ok=True)
        except OSError:
            current_app.logger.exception("Could not remove old private resume")


def get_company_job(job_id):
    """Return a job only if it belongs to the logged-in company."""

    job = db.get_or_404(Job, job_id)

    if not company_owns_job(job):
        abort(403)

    return job


def update_job_from_form(job):
    """Shared form validation for creating and editing a job."""

    job.title = form_text("title", 150)
    job.description = form_text("description", 10000, required=False)
    job.skills = form_text("skills", 200)
    job.experience = form_text("experience", 50)
    job.salary = form_text("salary", 50)

    # Blank eligibility values mean the company has not set that requirement.
    min_cgpa = request.form.get("min_cgpa", "").strip()

    if min_cgpa:
        try:
            job.min_cgpa = float(min_cgpa)
        except ValueError:
            abort(400, description="Minimum CGPA must be a number.")

        if not 0 <= job.min_cgpa <= 10:
            abort(400, description="Minimum CGPA must be between 0 and 10.")
    else:
        job.min_cgpa = None

    job.eligible_department = form_text("eligible_department", 100, required=False) or None
    deadline = request.form.get("deadline", "").strip()

    if deadline:
        try:
            new_deadline = date.fromisoformat(deadline)
        except ValueError:
            abort(400, description="Enter a valid application deadline.")

        # Reject a new past deadline, but allow an existing expired date to stay unchanged.
        if new_deadline < portal_now().date() and new_deadline != job.deadline:
            abort(400, description="The application deadline cannot be in the past.")

        job.deadline = new_deadline
    else:
        job.deadline = None


def portal_now():
    """Campus dates and interview times use Indian Standard Time (IST)."""

    return datetime.now(timezone(timedelta(hours=5, minutes=30))).replace(tzinfo=None)


def normalize_department(department):
    # Ignore repeated spaces and capitalization when comparing department names.
    return " ".join((department or "").split()).casefold()


def deadline_status(job):

    if job.deadline:
        # The deadline remains valid through its full date in IST.
        remaining = (job.deadline - portal_now().date()).days

        if remaining < 0:
            return "Expired"

        if remaining <= 3:
            return "Closing soon"

    return "Open"


def eligibility_error(job, student):
    """Return a reason a student cannot apply, or None if eligible."""

    if deadline_status(job) == "Expired":
        return "Application deadline has passed."

    if student is None:
        return "Complete your student profile first."

    # Only apply CGPA and department checks when the job defines those restrictions.
    if job.min_cgpa is not None and (student.cgpa is None or not student.cgpa >= job.min_cgpa):
        return f"Minimum CGPA required: {job.min_cgpa:g}."

    if job.eligible_department and normalize_department(student.department) != normalize_department(job.eligible_department):
        return f"Only students from {job.eligible_department} can apply."

    return None


def department_options():
    """Offer existing department names without changing older student profiles."""

    return sorted({profile.department for profile in StudentProfile.query.all() if profile.department}, key=str.casefold)


def clear_interview(application):

    # Clear all interview fields together so cancelled scheduling details are not left behind.
    application.interview_date = None
    application.interview_mode = None
    application.interview_details = None


def database_error(error):

    # Undo uncommitted database changes and log the error privately.
    db.session.rollback()
    current_app.logger.exception("Database operation failed")

    return render_template(
        "error.html", code=500,
        message="The database operation could not be completed. Please try again."
    ), 500


def internal_error(error):

    db.session.rollback()

    # Flask logs unhandled exceptions. Never expose their details to users.
    return render_template(
        "error.html", code=500,
        message="Something went wrong. Please try again later."
    ), 500
