from datetime import datetime

from flask import Blueprint, abort, flash, g, redirect, render_template, request, url_for

from models import db, StudentProfile, CompanyProfile, Job, Application
from utils import (
    role_required, form_text, valid_website, company_has_student,
    company_owns_job, get_company_job, update_job_from_form,
    department_options, portal_now, clear_interview,
)


company_bp = Blueprint("company", __name__)


@company_bp.route("/company_dashboard")
@role_required("company")
def company_dashboard():

    # Use the logged-in company profile to limit dashboard data to its own jobs.
    company = g.user.company_profile

    if company:
        jobs = Job.query.filter_by(company_id=company.id).all()
        job_data = []
        all_shortlisted = []
        all_selected = []

        # Collect counts and candidate lists for each job on the company dashboard.
        for job in jobs:
            total_apps = Application.query.filter_by(job_id=job.id).count()
            shortlisted = Application.query.filter_by(job_id=job.id, status="Shortlisted").all()
            all_shortlisted.extend(shortlisted)
            selected = Application.query.filter_by(job_id=job.id, status="Selected").all()
            all_selected.extend(selected)
            job_data.append({"job": job, "total_apps": total_apps})

        return render_template("company_dashboard.html", company=company, jobs=job_data, shortlisted=all_shortlisted, selected=all_selected)

    else:
        return render_template("company_dashboard.html")


@company_bp.route("/company_profile", methods=["GET", "POST"])
@role_required("company")
def company_profile():

    company = g.user.company_profile

    if request.method == "POST":
        company_name = form_text("company_name", 150)
        industry = form_text("industry", 100)
        website = form_text("website", 150)
        location = form_text("location", 100)

        if not valid_website(website):
            abort(400, description="Enter a valid website starting with http:// or https://.")

        # Create the profile on the first save; otherwise update the existing record.
        if not company:
            company = CompanyProfile(user_id=g.user.id)
            db.session.add(company)

        company.company_name = company_name
        company.industry = industry
        company.website = website
        company.location = location
        db.session.commit()

        flash("Company profile saved.", "success")

        return redirect(url_for("company.company_dashboard"))

    return render_template("company_profile.html", company=company)


@company_bp.route("/post-job", methods=["GET", "POST"])
@role_required("company")
def job_post():

    company = g.user.company_profile

    if not company:
        flash("Please complete your company profile first.", "warning")

        return redirect(url_for("company.company_profile"))

    if request.method == "POST":
        # Create a job for this company using the shared form validation helper.
        job = Job(company_id=company.id)
        update_job_from_form(job)
        db.session.add(job)
        db.session.commit()

        flash("Job posted successfully. Awaiting admin approval.", "success")

        return redirect(url_for("company.company_dashboard"))

    return render_template("post_job.html", job=None, departments=department_options())


@company_bp.route("/company/student/<int:student_id>")
@role_required("company")
def view_student_detail(student_id):

    student = db.get_or_404(StudentProfile, student_id)

    # A company may view a student only if they applied to one of its jobs.
    if not company_has_student(student_id):
        abort(403)

    # Do not expose applications the student made to other companies.
    applications = [
        application for application in student.applications
        if company_owns_job(application.job)
    ]

    return render_template(
        "student_detail.html", student=student,
        applications=applications, total_applied=len(applications)
    )


@company_bp.route("/delete-job/<int:job_id>", methods=["POST"])
@role_required("company")
def delete_job(job_id):

    job = get_company_job(job_id)

    # Ask for confirmation if deleting the job would also delete applications.
    application_count = Application.query.filter_by(job_id=job.id).count()

    if application_count > 0:
        return render_template("delete_warning.html", job=job, application_count=application_count)

    db.session.delete(job)
    db.session.commit()

    flash("Job deleted successfully.", "success")

    return redirect(url_for("company.company_dashboard"))


@company_bp.route("/confirm-delete/<int:job_id>", methods=["POST"])
@role_required("company")
def confirm_delete(job_id):

    job = get_company_job(job_id)

    # Delete dependent applications before the job.
    Application.query.filter_by(job_id=job.id).delete()
    db.session.delete(job)
    db.session.commit()

    flash("Job and its applications deleted successfully.", "success")

    return redirect(url_for("company.company_dashboard"))


@company_bp.route("/toggle-job/<int:job_id>", methods=["POST"])
@role_required("company")
def toggle_job(job_id):

    job = get_company_job(job_id)

    job.is_closed = not job.is_closed
    db.session.commit()

    flash("Job closed." if job.is_closed else "Job reopened.", "success")

    return redirect(url_for("company.company_dashboard"))


@company_bp.route("/edit-job/<int:job_id>", methods=["GET", "POST"])
@role_required("company")
def edit_job(job_id):

    job = get_company_job(job_id)

    if request.method == "POST":
        update_job_from_form(job)
        # Edited job details must be reviewed again before students can apply.
        job.is_approved = False
        db.session.commit()

        flash("Job updated. Awaiting admin approval.", "success")

        return redirect(url_for("company.company_dashboard"))

    return render_template("edit_job.html", job=job, departments=department_options())


@company_bp.route("/job-applications/<int:job_id>")
@role_required("company")
def view_applications(job_id):

    job = get_company_job(job_id)
    applications = job.applications

    return render_template("applications.html", applications=applications)


@company_bp.route("/toggle-status/<int:app_id>/<string:action>", methods=["POST"])
@role_required("company")
def toggle_status(app_id, action):

    application = db.get_or_404(Application, app_id)

    if not company_owns_job(application.job):
        abort(403)

    # Clicking the same action again reverses that status according to the rules below.
    if action == "shortlist":
        application.status = "Applied" if application.status == "Shortlisted" else "Shortlisted"
    elif action == "select":
        application.status = "Shortlisted" if application.status == "Selected" else "Selected"
    elif action == "reject":
        application.status = "Applied" if application.status == "Rejected" else "Rejected"
    else:
        abort(400, description="Invalid application action.")

    # Remove the interview when the application is no longer shortlisted.
    if application.status != "Shortlisted":
        clear_interview(application)

    db.session.commit()

    flash(f"Application status updated to {application.status}.", "success")

    # Only use an explicit, known local destination after submitting.
    if request.form.get("return_to") == "applicants":
        return redirect(url_for("company.view_applications", job_id=application.job_id))

    return redirect(url_for("company.company_dashboard"))


@company_bp.route("/interview/<int:app_id>", methods=["GET", "POST"])
@role_required("company")
def schedule_interview(app_id):

    application = db.get_or_404(Application, app_id)

    if not company_owns_job(application.job):
        abort(403)

    # Only shortlisted applicants can have an interview booked.
    if application.status != "Shortlisted":
        abort(409, description="Only shortlisted applicants can have an interview scheduled.")

    if request.method == "POST":
        # Convert the local date and time submitted by the HTML form into a datetime.
        try:
            interview_date = datetime.strptime(request.form.get("interview_date", ""), "%Y-%m-%dT%H:%M")
        except ValueError:
            abort(400, description="Enter a valid interview date and time.")

        # Compare with the portal time in IST so interviews cannot be booked in the past.
        if interview_date <= portal_now():
            abort(400, description="The interview must be scheduled in the future.")

        mode = request.form.get("interview_mode")

        if mode not in ("Online", "In person"):
            abort(400, description="Select a valid interview mode.")

        details = form_text("interview_details", 1000)

        application.interview_date = interview_date
        application.interview_mode = mode
        application.interview_details = details
        db.session.commit()

        flash("Interview scheduled successfully.", "success")

        return redirect(url_for("company.view_applications", job_id=application.job_id))

    return render_template("schedule_interview.html", application=application)


@company_bp.route("/cancel-interview/<int:app_id>", methods=["POST"])
@role_required("company")
def cancel_interview(app_id):

    application = db.get_or_404(Application, app_id)

    if not company_owns_job(application.job):
        abort(403)

    # Cancel only the interview details; keep the application and its status.
    clear_interview(application)
    db.session.commit()

    flash("Interview cancelled.", "success")

    return redirect(url_for("company.view_applications", job_id=application.job_id))
