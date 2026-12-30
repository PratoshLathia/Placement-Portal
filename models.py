import sqlite3
from datetime import datetime, timezone

from flask_sqlalchemy import SQLAlchemy
from sqlalchemy import event
from sqlalchemy.engine import Engine


# Define the database once. app.py connects it to Flask.
db = SQLAlchemy()


# SQLite requires foreign-key enforcement to be enabled for each connection.
@event.listens_for(Engine, "connect")
def enable_sqlite_foreign_keys(connection, _):
    if isinstance(connection, sqlite3.Connection):
        connection.execute("PRAGMA foreign_keys=ON")


# Shared login information for administrators, students and companies.
class User(db.Model):
    __tablename__ = "users"

    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(100), nullable=False)
    email = db.Column(db.String(120), nullable=False, unique=True)
    password = db.Column(db.String(200), nullable=False)
    role = db.Column(db.String(20), nullable=False)
    is_active = db.Column(db.Boolean, default=True)
    is_approved = db.Column(db.Boolean, default=False)
    created_at = db.Column(db.DateTime, default=lambda: datetime.now(timezone.utc))

    # A user can have at most one profile of each type; the profile foreign keys are unique.
    student_profile = db.relationship("StudentProfile", back_populates="user", uselist=False)

    company_profile = db.relationship("CompanyProfile", back_populates="user", uselist=False)


# Student details and a reference to the privately stored resume file.
class StudentProfile(db.Model):
    __tablename__ = "student_profiles"

    id = db.Column(db.Integer, primary_key=True)

    user_id = db.Column(db.Integer, db.ForeignKey("users.id"), nullable=False, unique=True)

    department = db.Column(db.String(100))
    cgpa = db.Column(db.Float)
    skills = db.Column(db.String(200))
    resume = db.Column(db.String(200))

    user = db.relationship("User", back_populates="student_profile")

    applications = db.relationship("Application", back_populates="student")


# Company details connected to the company user account.
class CompanyProfile(db.Model):
    __tablename__ = "company_profiles"

    id = db.Column(db.Integer, primary_key=True)

    user_id = db.Column(db.Integer, db.ForeignKey("users.id"), nullable=False, unique=True)

    company_name = db.Column(db.String(150))
    industry = db.Column(db.String(100))
    website = db.Column(db.String(150))
    location = db.Column(db.String(100))

    user = db.relationship("User", back_populates="company_profile")

    jobs = db.relationship("Job", back_populates="company")


# A job belongs to a company profile and can receive many applications.
class Job(db.Model):
    __tablename__ = "jobs"

    id = db.Column(db.Integer, primary_key=True)

    company_id = db.Column(db.Integer, db.ForeignKey("company_profiles.id"), nullable=False)

    title = db.Column(db.String(150))
    description = db.Column(db.Text)
    skills = db.Column(db.String(200))
    experience = db.Column(db.String(50))
    salary = db.Column(db.String(50))
    # These eligibility fields are optional; an empty value means no restriction.
    min_cgpa = db.Column(db.Float)
    eligible_department = db.Column(db.String(100))
    deadline = db.Column(db.Date)
    # New jobs need admin approval and can later be closed by the company.
    is_approved = db.Column(db.Boolean, default=False)
    is_closed = db.Column(db.Boolean, default=False)
    posted_at = db.Column(db.DateTime, default=lambda: datetime.now(timezone.utc))

    company = db.relationship("CompanyProfile", back_populates="jobs")

    applications = db.relationship("Application", back_populates="job")


# Links a student to a job and records the recruitment status.
class Application(db.Model):
    __tablename__ = "applications"
    # Prevent the same student from applying to the same job more than once.
    __table_args__ = (
        db.Index("uq_application_job_student", "job_id", "student_id", unique=True),
    )

    id = db.Column(db.Integer, primary_key=True)

    job_id = db.Column(db.Integer, db.ForeignKey("jobs.id"), nullable=False)

    student_id = db.Column(db.Integer, db.ForeignKey("student_profiles.id"), nullable=False)

    status = db.Column(db.String(50), default="Applied")
    # Interview details remain empty until a company schedules an interview.
    interview_date = db.Column(db.DateTime)
    interview_mode = db.Column(db.String(20))
    interview_details = db.Column(db.Text)
    applied_at = db.Column(db.DateTime, default=lambda: datetime.now(timezone.utc))

    job = db.relationship("Job", back_populates="applications")

    student = db.relationship("StudentProfile", back_populates="applications")
