import re

from flask import Blueprint, abort, current_app, flash, g, redirect, render_template, request, send_from_directory, url_for
from sqlalchemy.exc import IntegrityError
from werkzeug.utils import secure_filename

from models import db, StudentProfile, CompanyProfile, Job, Application
from utils import role_required, form_text, available_jobs, save_resume, delete_private_resume, company_has_student, eligibility_error, department_options


student_bp = Blueprint("student", __name__)


@student_bp.route("/student_dashboard")
@role_required("student")
def student_dashboard():

    student = g.user.student_profile

    search = request.args.get("search")
    # Start with jobs from active, approved companies that are approved and not closed.
    jobs_query = available_jobs()

    # Match the search text against company names, job titles or required skills.
    if search:
        jobs_query = jobs_query.filter(
            (CompanyProfile.company_name.ilike(f"%{search}%")) |
            (Job.title.ilike(f"%{search}%")) |
            (Job.skills.ilike(f"%{search}%"))
        )

    jobs = jobs_query.all()

    # Look up existing applications to show their status instead of another Apply button.
    applied_job_ids = []
    status = {}

    if student:
        for app in student.applications:
            applied_job_ids.append(app.job_id)
            status[app.job_id] = app.status

    # Calculate an eligibility message for each job before displaying the dashboard.
    eligibility = {job.id: eligibility_error(job, student) for job in jobs}

    return render_template(
        "student_dashboard.html", student=student, jobs=jobs,
        applied_job_ids=applied_job_ids, status=status, eligibility=eligibility
    )


@student_bp.route("/student_profile", methods=["GET", "POST"])
@role_required("student")
def student_profile():

    student = g.user.student_profile

    if request.method == "POST":
        department = form_text("department", 100)
        skills = form_text("skills", 200)

        # Convert the form value to a number, then validate the CGPA range.
        try:
            cgpa = float(request.form.get("cgpa", ""))
        except ValueError:
            abort(400, description="Enter a valid CGPA.")

        if not 0 <= cgpa <= 10:
            abort(400, description="CGPA must be between 0 and 10.")

        # Keep the previous resume if no replacement is uploaded.
        old_resume = student.resume if student else None
        new_resume = save_resume(request.files.get("resume"))

        # Create the student profile only if it does not already exist.
        if student is None:
            student = StudentProfile(user_id=g.user.id)
            db.session.add(student)

        student.department = department
        student.cgpa = cgpa
        student.skills = skills
        student.resume = new_resume or old_resume

        # If saving fails, roll back the database and remove the newly uploaded file.
        try:
            db.session.commit()
        except Exception:
            db.session.rollback()
            delete_private_resume(new_resume)
            raise

        # Remove the old file only after the new profile information has been saved.
        if new_resume:
            delete_private_resume(old_resume)

        flash("Student profile saved.", "success")

        return redirect(url_for("student.student_dashboard"))

    return render_template("student_profile.html", student=student, departments=department_options())


@student_bp.route("/apply-job/<int:job_id>", methods=["POST"])
@role_required("student")
def apply_job(job_id):

    student = g.user.student_profile

    if not student:
        flash("Please complete your student profile first.", "warning")

        return redirect(url_for("student.student_profile"))

    # Recheck job availability on the server instead of trusting the dashboard button.
    job = available_jobs().filter(Job.id == job_id).first()

    if not job:
        abort(404, description="This job is not available for applications.")

    # Check whether this student has already applied for the selected job.
    existing = Application.query.filter_by(job_id=job_id, student_id=student.id).first()

    if existing:
        abort(409, description="You have already applied for this job.")

    # Enforce CGPA, department and deadline requirements on the server.
    reason = eligibility_error(job, student)

    if reason:
        abort(403, description=reason)

    application = Application(job_id=job_id, student_id=student.id)
    db.session.add(application)

    try:
        db.session.commit()
    # The database unique index prevents duplicate applications even during simultaneous requests.
    except IntegrityError:
        db.session.rollback()
        abort(409, description="Application could not be saved. It may already exist.")

    flash("Application submitted successfully.", "success")

    return redirect(url_for("student.student_dashboard"))


@student_bp.route("/my_applications/<int:student_id>")
@role_required("student")
def my_applications(student_id):

    student = db.get_or_404(StudentProfile, student_id)

    # Prevent students from viewing another student's application history by changing the URL.
    if student.user_id != g.user.id:
        abort(403)

    applications = Application.query.filter_by(student_id=student_id).all()

    return render_template("my_applications.html", applications=applications)


@student_bp.route("/company_details/<int:company_id>")
@role_required("student")
def company_details(company_id):

    company = db.get_or_404(CompanyProfile, company_id)

    # Hide company details for accounts that are inactive or waiting for approval.
    if not company.user.is_active or not company.user.is_approved:
        abort(404)

    return render_template("company_details.html", company=company)


@student_bp.route("/resume/<int:student_id>")
@role_required("student", "company", "admin")
def download_resume(student_id):

    student = db.get_or_404(StudentProfile, student_id)

    # Students may download only their own resumes; companies need a related application.
    if g.user.role == "student" and student.user_id != g.user.id:
        abort(403)

    if g.user.role == "company" and not company_has_student(student_id):
        abort(403)

    # Accept only filenames generated by the private PDF upload helper.
    if not student.resume or not re.fullmatch(r"[0-9a-f]{32}\.pdf", student.resume):
        abort(404, description="No private resume available. The student may need to upload a new PDF.")

    # Send an authorized download without exposing the private storage folder.
    return send_from_directory(
        current_app.config["UPLOAD_FOLDER"], student.resume,
        as_attachment=True, mimetype="application/pdf",
        download_name=f"{secure_filename(student.user.name) or 'student'}-resume.pdf",
    )
