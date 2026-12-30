"""Small helpers for admin analytics and downloadable CSV reports."""
import csv
import io

from flask import Response, abort

from models import db, User, StudentProfile, Job, Application
from utils import normalize_department, deadline_status


# Supported CSV report names and their display labels on the analytics page.
REPORTS = {
    "students": "Students",
    "companies": "Companies",
    "jobs": "Job listings",
    "applications": "Applications",
    "selected": "Selected candidates",
    "departments": "Department statistics",
}


def percentage(count, total):
    # Avoid division by zero when there are no students.
    return round(count * 100 / total, 1) if total else 0


def placement_statistics():
    """Count students, not offers, so multiple selections do not inflate rates."""

    students = User.query.filter_by(role="student").order_by(User.id).all()
    # Get unique student user IDs with at least one selected application.
    selected_ids = {
        row[0] for row in db.session.query(StudentProfile.user_id)
        .join(Application).filter(Application.status == "Selected").distinct().all()
    }
    selected_count = sum(student.id in selected_ids for student in students)

    # Group students by normalized department name, including missing profiles.
    departments = {}

    for student in students:
        profile = student.student_profile
        department = profile.department if profile and profile.department else "Not specified"
        key = normalize_department(department) or "not specified"

        if key not in departments:
            departments[key] = {"department": department.strip() or "Not specified", "students": 0, "selected": 0}

        departments[key]["students"] += 1

        if student.id in selected_ids:
            departments[key]["selected"] += 1

    department_rows = sorted(departments.values(), key=lambda row: row["department"].casefold())

    for row in department_rows:
        row["rate"] = percentage(row["selected"], row["students"])

    # Keep every standard status visible, even when its count is zero.
    statuses = {"Applied": 0, "Shortlisted": 0, "Selected": 0, "Rejected": 0}

    for status, count in db.session.query(Application.status, db.func.count(Application.id)).group_by(Application.status):
        statuses[status or "Other"] = statuses.get(status or "Other", 0) + count

    return {
        "total_students": len(students),
        "selected_students": selected_count,
        "selection_rate": percentage(selected_count, len(students)),
        "total_companies": User.query.filter_by(role="company").count(),
        "total_jobs": Job.query.count(),
        "total_applications": sum(statuses.values()),
        "departments": department_rows,
        "statuses": statuses,
    }


def csv_cell(value):
    """Keep user-entered text from becoming an Excel/Sheets formula."""

    if isinstance(value, str) and (
        value.lstrip().startswith(("=", "+", "-", "@")) or value.startswith(("\t", "\r", "\n"))
    ):
        return "'" + value

    return value if value is not None else ""


def csv_download(report):

    # Build the CSV in memory instead of storing a report file on the server.
    output = io.StringIO(newline="")
    writer = csv.writer(output)

    # Choose the column headers and data rows for the requested report.
    if report == "students":
        headers = ["User ID", "Name", "Email", "Department", "CGPA", "Skills", "Active"]
        rows = []

        for user in User.query.filter_by(role="student").order_by(User.id):
            profile = user.student_profile
            rows.append(
                [
                    user.id, user.name, user.email, profile.department if profile else None,
                    profile.cgpa if profile else None, profile.skills if profile else None, user.is_active
                ]
            )
    elif report == "companies":
        headers = ["User ID", "Contact name", "Email", "Company", "Industry", "Website", "Location", "Approved", "Active"]
        rows = []

        for user in User.query.filter_by(role="company").order_by(User.id):
            profile = user.company_profile
            rows.append(
                [
                    user.id, user.name, user.email, profile.company_name if profile else None,
                    profile.industry if profile else None, profile.website if profile else None,
                    profile.location if profile else None, user.is_approved, user.is_active
                ]
            )
    elif report == "jobs":
        headers = [
            "Job ID", "Title", "Company", "Skills", "Experience", "Salary", "Minimum CGPA",
            "Eligible department", "Deadline (IST)", "Approved", "Closed", "Deadline status"
        ]
        rows = [
            [
                job.id, job.title, job.company.company_name, job.skills, job.experience, job.salary,
                job.min_cgpa, job.eligible_department or "All departments", job.deadline,
                job.is_approved, job.is_closed, deadline_status(job)
            ]
            for job in Job.query.order_by(Job.id)
        ]
    elif report in ("applications", "selected"):
        headers = [
            "Application ID", "Student", "Email", "Department", "CGPA", "Company", "Job",
            "Status", "Applied at (UTC)", "Interview date/time (IST)", "Interview mode", "Interview details"
        ]
        query = Application.query

        if report == "selected":
            query = query.filter_by(status="Selected")

        rows = [
            [
                application.id, application.student.user.name, application.student.user.email,
                application.student.department, application.student.cgpa, application.job.company.company_name,
                application.job.title, application.status, application.applied_at,
                application.interview_date, application.interview_mode, application.interview_details
            ]
            for application in query.order_by(Application.id)
        ]
    elif report == "departments":
        headers = ["Department", "Registered students", "Selected students", "Selection rate (%)"]
        rows = [
            [row["department"], row["students"], row["selected"], row["rate"]]
            for row in placement_statistics()["departments"]
        ]

    else:
        abort(404)

    writer.writerow(headers)

    # Sanitize each cell before writing it to the CSV.
    for row in rows:
        writer.writerow([csv_cell(value) for value in row])

    # UTF-8 BOM helps Excel display Indian names and other Unicode correctly.
    return Response(
        "\ufeff" + output.getvalue(),
        content_type="text/csv; charset=utf-8",
        headers={"Content-Disposition": f'attachment; filename="placement-{report}.csv"'},
    )
