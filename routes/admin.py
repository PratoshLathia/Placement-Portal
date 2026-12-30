from flask import Blueprint, flash, redirect, render_template, request, url_for

from models import db, User, Job, Application
from utils import role_required
from reports import REPORTS, placement_statistics, csv_download


admin_bp = Blueprint("admin", __name__)


# The role_required decorator restricts these routes to administrators.
@admin_bp.route("/admin_dashboard")
@role_required("admin")
def admin_dashboard():

    student_search = request.args.get("student_search")
    company_search = request.args.get("company_search")

    # Calculate the dashboard totals separately from the filtered search results.
    total_students = User.query.filter_by(role="student").count()
    total_companies = User.query.filter_by(role="company").count()
    total_jobs = Job.query.count()
    total_applications = Application.query.count()

    # Collect company accounts and jobs waiting for administrator approval.
    pending_companies = User.query.filter_by(role="company", is_approved=False).all()
    pending_jobs = Job.query.filter_by(is_approved=False).all()

    # Search by name or email without making the search case-sensitive.
    students_query = User.query.filter_by(role="student")

    if student_search:
        students_query = students_query.filter(
            (User.name.ilike(f"%{student_search}%")) |
            (User.email.ilike(f"%{student_search}%"))
        )

    all_students = students_query.all()

    companies_query = User.query.filter_by(role="company")

    if company_search:
        companies_query = companies_query.filter(
            (User.name.ilike(f"%{company_search}%")) |
            (User.email.ilike(f"%{company_search}%"))
        )

    all_companies = companies_query.all()

    # Show the most recently posted jobs first.
    all_jobs = Job.query.order_by(Job.posted_at.desc()).all()

    return render_template(
        "admin_dashboard.html",
        total_students=total_students,
        total_companies=total_companies,
        total_jobs=total_jobs,
        total_applications=total_applications,
        pending_companies=pending_companies,
        pending_jobs=pending_jobs,
        all_students=all_students,
        all_companies=all_companies,
        all_jobs=all_jobs
    )


# Account and job changes use POST rather than GET to work with CSRF protection.
@admin_bp.route("/admin/user/<int:user_id>/toggle", methods=["POST"])
@role_required("admin")
def toggle_user(user_id):

    # Restrict this action to student and company accounts, not administrators.
    user = User.query.filter(User.id == user_id, User.role.in_(("student", "company"))).first_or_404()

    user.is_active = not user.is_active
    db.session.commit()

    flash("Account activated." if user.is_active else "Account deactivated.", "success")

    return redirect(url_for("admin.admin_dashboard"))


@admin_bp.route("/admin/company/<int:user_id>")
@role_required("admin")
def admin_view_company(user_id):

    # An account can exist before its company profile has been completed.
    user = User.query.filter_by(id=user_id, role="company").first_or_404()
    company_profile = user.company_profile
    jobs = company_profile.jobs if company_profile else []

    return render_template("admin_company_detail.html", user=user, company_profile=company_profile, jobs=jobs)


@admin_bp.route("/admin/job/<int:job_id>/applications")
@role_required("admin")
def admin_job_applications(job_id):

    job = db.get_or_404(Job, job_id)
    applications = Application.query.filter_by(job_id=job.id).all()

    return render_template("admin_job_applications.html", job=job, applications=applications)


# Blacklisting blocks access without deleting the user or their records.
@admin_bp.route("/admin/company/<int:user_id>/blacklist", methods=["POST"])
@role_required("admin")
def blacklist_company(user_id):

    user = User.query.filter_by(id=user_id, role="company").first_or_404()

    user.is_active = False
    db.session.commit()

    flash("Company blacklisted.", "success")

    return redirect(url_for("admin.admin_dashboard"))


@admin_bp.route("/admin/company/<int:user_id>/unblacklist", methods=["POST"])
@role_required("admin")
def unblacklist_company(user_id):

    user = User.query.filter_by(id=user_id, role="company").first_or_404()

    user.is_active = True
    db.session.commit()

    flash("Company unblacklisted.", "success")

    return redirect(url_for("admin.admin_dashboard"))


# Company approval is separate from account activity and job approval.
@admin_bp.route("/admin/company/<int:user_id>/approve", methods=["POST"])
@role_required("admin")
def approve_company(user_id):

    user = User.query.filter_by(id=user_id, role="company").first_or_404()

    user.is_approved = True
    db.session.commit()

    flash("Company approved.", "success")

    return redirect(url_for("admin.admin_dashboard"))


@admin_bp.route("/admin/company/<int:user_id>/reject", methods=["POST"])
@role_required("admin")
def reject_company(user_id):

    user = User.query.filter_by(id=user_id, role="company").first_or_404()

    user.is_approved = False
    db.session.commit()

    flash("Company approval revoked.", "success")

    return redirect(url_for("admin.admin_dashboard"))


# Approved jobs can be visible to students if the other availability checks pass.
@admin_bp.route("/admin/job/<int:job_id>/approve", methods=["POST"])
@role_required("admin")
def approve_job(job_id):

    job = db.get_or_404(Job, job_id)

    job.is_approved = True
    db.session.commit()

    flash("Job approved.", "success")

    return redirect(url_for("admin.admin_dashboard"))


@admin_bp.route("/admin/job/<int:job_id>/reject", methods=["POST"])
@role_required("admin")
def reject_job(job_id):

    job = db.get_or_404(Job, job_id)

    job.is_approved = False
    db.session.commit()

    flash("Job rejected.", "success")

    return redirect(url_for("admin.admin_dashboard"))


@admin_bp.route("/admin/student/<int:user_id>")
@role_required("admin")
def admin_view_student(user_id):

    user = User.query.filter_by(id=user_id, role="student").first_or_404()
    # Handle accounts with no student profile or applications yet.
    student = user.student_profile
    applications = student.applications if student else []

    return render_template("admin_student_detail.html", user=user, student=student, applications=applications)


@admin_bp.route("/admin/student/<int:user_id>/blacklist", methods=["POST"])
@role_required("admin")
def blacklist_student(user_id):

    user = User.query.filter_by(id=user_id, role="student").first_or_404()

    user.is_active = False
    db.session.commit()

    flash("Student blacklisted.", "success")

    return redirect(url_for("admin.admin_dashboard"))


@admin_bp.route("/admin/student/<int:user_id>/unblacklist", methods=["POST"])
@role_required("admin")
def unblacklist_student(user_id):

    user = User.query.filter_by(id=user_id, role="student").first_or_404()

    user.is_active = True
    db.session.commit()

    flash("Student unblacklisted.", "success")

    return redirect(url_for("admin.admin_dashboard"))


# Analytics and CSV downloads use the shared reporting helpers.
@admin_bp.route("/admin/analytics")
@role_required("admin")
def analytics():
    return render_template("analytics.html", stats=placement_statistics(), reports=REPORTS)


@admin_bp.route("/admin/export/<string:report>")
@role_required("admin")
def export_report(report):
    return csv_download(report)
