# Placement Portal

A full-stack campus recruitment portal built with **Flask**, **SQLAlchemy**, **SQLite** and **Bootstrap 5**. It brings together administrators, recruiters and students to manage job approvals, eligibility, applications, interviews and placement analytics.

**Status:** Functional local-development application.

## Table of Contents

- [About the Project](#about-the-project)
- [Features](#features)
- [Tech Stack](#tech-stack)
- [Getting Started](#getting-started)
- [Application Screenshots](#application-screenshots)
- [Database Schema](#database-schema)
- [Architecture](#architecture)
- [Placement Workflow](#placement-workflow)
- [Security](#security)
- [Web Routes](#web-routes)
- [Project Structure](#project-structure)
- [Limitations & Future Enhancements](#limitations--future-enhancements)
- [License](#license)
- [Author](#author)

---

## About the Project

Institutes require efficient systems to manage campus recruitment processes involving students, companies, and placement drives. This Placement Portal provides a centralized system with role-based access control for three user types:

- **Admin** — Approves companies, jobs, and manages all users
- **Company** — Posts jobs and manages applicant status
- **Student** — Searches jobs and tracks applications

---

## Features

### 🔐 Admin

- Approve / reject company registrations
- Approve / reject job postings
- Blacklist / unblacklist students and companies
- Dashboard with statistics and search
- Placement analytics, department-wise selection rates and CSV exports

### 🏢 Company

- Create and update company profile
- Post, edit, open/close job listings with optional CGPA, department and deadline requirements
- View applicants per job
- Manage application status (shortlist / select / reject)
- Schedule, reschedule and cancel interviews for shortlisted applicants

### 🎓 Student

- Create and update student profile (with resume upload)
- Search jobs by company name, title, or skills
- Apply to jobs (duplicate prevention enforced)
- Track application status and scheduled interview details
- See eligibility and deadline status before applying

### ⚙️ System

- Database-backed role and account-status checks on protected routes
- Password hashing using Werkzeug
- POST-only mutations protected by CSRF tokens
- Private PDF resume downloads with ownership checks
- Multi-stage approval workflows
- Safe job deletion with confirmation
- Responsive UI with Bootstrap 5

---

## Tech Stack

| Layer | Technology |
|-------|-----------|
| Language | Python |
| Backend Framework | Flask 3.1.3 |
| ORM | SQLAlchemy 2.0.48 / Flask-SQLAlchemy 3.1.1 |
| Database | SQLite |
| Template Engine | Jinja2 3.1.6 |
| Frontend | HTML, CSS, Bootstrap 5 (including analytics progress bars) |
| CSV Reports | Python built-in csv module |
| Auth & Sessions | Flask sessions + Werkzeug password hashing |
| Form Security | Flask-WTF (CSRF protection) |
| Configuration | python-dotenv |
| Resume Validation | pypdf |

> Full dependency list: see [`requirements.txt`](requirements.txt)

---

## Getting Started

### Prerequisites

- Python 3.11 or newer (Python 3.12 recommended) and pip.
- A code editor such as VS Code.
- Internet access to install dependencies and load the Bootstrap stylesheet from its CDN.

### Local setup — Windows (PowerShell)

Follow these steps once for a fresh installation.

#### Step 1: Download and open the project

Extract the ZIP (or clone/download the repository), then open the **Placement-Portal** folder in VS Code. Open **Terminal > New Terminal** and make sure the terminal is in the folder containing `app.py` and `requirements.txt`.

Check that Python is available:

```powershell
python --version
```

#### Step 2: Create and activate a virtual environment

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
```

The terminal prompt should now begin with `(.venv)`. If PowerShell prevents activation, open a Command Prompt terminal instead and run `.venv\Scripts\activate.bat`.

#### Step 3: Install the required packages

```powershell
python -m pip install -r requirements.txt
```

#### Step 4: Configure the environment variables

Create your private configuration file **only if `.env` does not already exist**:

```powershell
Copy-Item .env.example .env
```

Generate a random secret key:

```powershell
python -c "import secrets; print(secrets.token_hex(32))"
```

Copy the printed key, then open `.env`:

```powershell
notepad .env
```

Replace the empty value after `SECRET_KEY=` with your generated key. Leave the remaining settings unchanged for a standard local installation:

```dotenv
SECRET_KEY=PASTE_YOUR_GENERATED_KEY_HERE
DATABASE_URL=sqlite:///placement.db
SESSION_COOKIE_SECURE=0
MAX_RESUME_MB=5
```

Replace the placeholder with the actual generated key, save and close the file. Never commit or share the private `.env` file. Keep the same secret key between restarts.

#### Step 5: Create the administrator and database

```powershell
python -m flask --app app create-admin
```

Enter your chosen email and password (8–128 characters), then confirm the password. The command creates the SQLite database and all five tables if needed, and saves the administrator with a hashed password. The default database path is `instance/placement.db`. There are no hardcoded administrator credentials.

You do not need to run `init-db` separately. Run `create-admin` only once when creating your administrator.

#### Step 6: Start the application

```powershell
python app.py
```

Open [http://127.0.0.1:5000/](http://127.0.0.1:5000/) in your browser. Log in with the administrator credentials you just created, or register a student or company account.

Keep the terminal running while using the application. Press **Ctrl+C** in the terminal to stop the server.

### Local setup — macOS / Linux

1. Download or clone the repository, open the project folder containing `app.py`, and open a terminal. Check Python using `python3 --version`.
2. Create and activate a virtual environment:

    ```bash
    python3 -m venv .venv
    source .venv/bin/activate
    ```

3. Install dependencies:

    ```bash
    python -m pip install -r requirements.txt
    ```

4. Create `.env` only if it does not already exist, and generate the secret key:

    ```bash
    cp .env.example .env
    python -c "import secrets; print(secrets.token_hex(32))"
    ```

    Open `.env` in your editor, paste the generated key into `SECRET_KEY=`, keep the other default settings, and save the file.

5. Create the administrator and initialize the database:

    ```bash
    python -m flask --app app create-admin
    ```

    Enter and confirm your chosen password when prompted.

6. Start the app and open [http://127.0.0.1:5000/](http://127.0.0.1:5000/):

    ```bash
    python app.py
    ```

### Running again after the first setup

Open a terminal in the project folder and activate the existing virtual environment.

**Windows (PowerShell):**

```powershell
.\.venv\Scripts\Activate.ps1
python app.py
```

**macOS / Linux:**

```bash
source .venv/bin/activate
python app.py
```

Open [http://127.0.0.1:5000/](http://127.0.0.1:5000/). You do not need to reinstall packages, generate another secret key, recreate the administrator, or reset the database. Existing records are retained.

### Try the recruitment workflow

1. Register a company and a student account.
2. Sign in as the administrator to approve the company.
3. Sign in as the company, complete the profile, and post a job. Approve the job through the administrator dashboard.
4. Complete the student profile, apply for an eligible job, and track the application. The company can shortlist the student and schedule an interview.
5. Use the administrator analytics page to review placement statistics and export CSV reports.

Use fictional data for local demos. No public deployment or demo credentials are provided.

### Environment variables

| Variable | Meaning |
|----------|---------|
| `SECRET_KEY` | Required, a random secret of at least 32 characters. Keep it stable between restarts and never publish it. |
| `DATABASE_URL` | Optional SQLAlchemy database URI; defaults to `sqlite:///placement.db` inside the instance folder. |
| `SESSION_COOKIE_SECURE` | Set to `1` when serving through HTTPS; use `0` for local HTTP development. |
| `MAX_RESUME_MB` | Positive integer PDF resume size limit in MB (default: 5). Request size is set 1 MB higher to allow multipart form fields. |

Existing shell/environment variables take priority over values in `.env`. The actual `.env` file is excluded by `.gitignore`. Resume storage stays inside the private instance directory; fixed security defaults stay in `config.py`.

### Database initialization and account management

The project starts with a fresh database. Flask-SQLAlchemy creates all tables, columns, indexes and constraints using `db.create_all()`. No database file or personal data is included in the repository. Running initialization again does not delete existing records.

If you want to initialize the database without creating an administrator or starting the app:

```bash
python -m flask --app app init-db
```

To reset the password for an existing account locally:

```bash
python -m flask --app app reset-password YOUR_EMAIL
```

Replace `YOUR_EMAIL` with the account's email address and choose a new password at the prompt.

Note: `db.create_all()` creates missing tables but does not alter existing tables. This project does not include schema migrations. If you change the models after collecting real data, use a migration tool and back up the database before changing its structure.

---

## Application Screenshots

These screenshots were captured from the running Flask application in Chromium, using only fictional demo users, companies, jobs and applications in a separate temporary database. The figures and dates are illustrative, not real placement records. No demo database, private resume or configured secret is included in the repository.

### Home page

Public landing page for students, companies and administrators.

![Home page](screenshots/01-home.png)

### Login

Session-based sign-in.

![Login](screenshots/02-login.png)

### Registration

Create a student or company account.

![Registration](screenshots/03-registration.png)

### Admin dashboard

Overview, pending approvals and user management (top of dashboard).

![Admin dashboard](screenshots/04-admin-dashboard.png)

### Placement analytics and CSV exports

Counts, department-wise selection rate, application statuses and six report export options.

![Placement analytics and CSV exports](screenshots/05-placement-analytics.png)

### Company dashboard

Company profile and shortlisted/selected applicants (top of dashboard).

![Company dashboard](screenshots/06-company-dashboard.png)

### Job posting and eligibility

Optional minimum CGPA, department and application deadline inputs.

![Job posting and eligibility](screenshots/07-job-posting-and-eligibility.png)

### Job applicants

Applicant status controls and scheduled interview details.

![Job applicants](screenshots/08-job-applicants.png)

### Interview scheduling

Reschedule a shortlisted applicant interview in IST.

![Interview scheduling](screenshots/09-interview-scheduling.png)

### Student dashboard

Job search, eligibility requirements and deadline badges.

![Student dashboard](screenshots/10-student-dashboard.png)

### Application history

Application statuses and interview details visible to the student.

![Application history](screenshots/11-application-history.png)

---

## Database Schema

The application uses five SQLAlchemy models backed by SQLite.

### Entity relationship diagram

![ER diagram showing users, student profiles, company profiles, jobs and applications](ER%20Diagram.png)

The diagram shows the five tables, their columns and foreign-key relationships. In addition, the database enforces unique email addresses, unique profile-to-user links and a composite unique index on `applications(job_id, student_id)` to prevent duplicate applications.

```
users
 ├── student_profiles   (One-to-One via user_id)
 └── company_profiles   (One-to-One via user_id)
          └── jobs      (One-to-Many via company_id)
                └── applications  (Many-to-Many bridge: student ↔ job)
```

### Tables

**`users`** — Base user table for all roles  
`id` · `name` · `email` · `password` · `role` · `is_active` · `is_approved` · `created_at`

**`student_profiles`** — Extended student info  
`id` · `user_id (FK)` · `department` · `cgpa` · `skills` · `resume`

**`company_profiles`** — Extended company info  
`id` · `user_id (FK)` · `company_name` · `industry` · `website` · `location`

**`jobs`** — Job postings by companies  
`id` · `company_id (FK)` · `title` · `description` · `skills` · `experience` · `salary` · `min_cgpa` · `eligible_department` · `deadline` · `is_approved` · `is_closed` · `posted_at`

**`applications`** — Association table (Student ↔ Job many-to-many; unique job/student pair)  
`id` · `job_id (FK)` · `student_id (FK)` · `status` · `applied_at` · `interview_date` · `interview_mode` · `interview_details`

> Application status values: `Applied` → `Shortlisted` → `Selected` / `Rejected`

---

## Architecture

The application uses a straightforward Flask structure:

- `models.py` defines the five database models.
- Four Flask Blueprints group authentication, admin, company and student routes in `routes/`. The package's `__init__.py` exports them for a single import in `app.py`.
- `utils.py` contains shared authorization, input validation, job ownership, private resume and error-handling helpers.
- `config.py` loads settings from a private `.env` file or environment variables.
- `commands.py` provides database initialization and account-management commands.
- `reports.py` calculates placement statistics and prepares CSV exports.
- Jinja2 templates render responsive Bootstrap pages with flash messages and friendly errors.

Blueprints are groups of related routes registered in `app.py`. For example, `routes/student.py` defines `student_bp = Blueprint("student", __name__)`; `routes/__init__.py` imports it, and `app.py` registers it using `app.register_blueprint(student_bp)`. The browser uses `/student_dashboard`; Python and Jinja use `url_for("student.student_dashboard")` to generate that address.

---

## Placement Workflow

The portal supports job eligibility, application deadlines, interview management, placement analytics and downloadable reports using the existing five database tables and four Blueprints.

### Job eligibility and deadlines

- Companies may set a minimum CGPA (0–10), one eligible department and an application deadline when posting or editing a job. All three fields are optional; leave them blank for no restriction.
- The department input suggests existing student department names. Matching ignores capitalization and extra whitespace. It does not automatically infer equivalences between different names (for example, "ME" and "Mechanical Engineering").
- Jobs remain subject to admin approval. Editing requirements also sends the job back for approval, as before.
- Students see eligibility and the reason they cannot apply. The backend enforces the same rules on every application POST, including direct requests, and continues to reject duplicates, closed jobs and unapproved/blacklisted companies.
- Deadline dates use Indian Standard Time (IST). Applications remain open through the selected date (until midnight IST). A deadline within the next three days including today is marked "Closing soon"; an elapsed deadline is marked "Expired". Expiry is checked on demand—no scheduled task or database flag changes are required. Companies can extend a deadline by editing the job and obtaining approval again.
- Previously applied students retain their applications even if the job later expires or the criteria change.
- Eligibility uses the student's self-entered profile; it does not verify official academic records.

### Interview scheduling

1. A company shortlists an applicant on its own job.
2. Click **Schedule interview** under the shortlisted student or applicant card.
3. Choose a future date/time (IST), mode (Online or In person), and meeting instructions/location.
4. Save, reschedule or cancel the interview. The student sees the details in **Application History**. Admins can view them in applicant/student details.
5. Moving an application out of Shortlisted clears its interview. This is a one-current-interview workflow, not a multi-round history or email/calendar system.

### Placement analytics

Open **Placement Analytics & CSV Reports** on the Admin Dashboard. The analytics page shows:

- Registered students and companies, total jobs and applications.
- Number of distinct students with at least one Selected application and selection rate (distinct selected students ÷ all registered students).
- Department-wise counts and selection rates (students without a department are grouped as "Not specified").
- Application counts by status. These count applications, not unique students.

Selection is a portal status; it does not prove a student accepted an offer or started employment. All registered students, including incomplete/blacklisted accounts, are counted in the denominator. Progress bars are built with Bootstrap and Jinja.

### CSV reports

Admins can download six UTF-8 CSV files from the analytics page: students, companies, jobs, applications, selected candidates, and department statistics. The selected candidates CSV has one row per selected application (and therefore may contain a student more than once). Passwords and stored resume filenames are excluded. User-entered text that might be interpreted as spreadsheet formulas is neutralized. Reports contain personal data: keep exported files private.

---

## Security

- **Password hashing:** Passwords are hashed with Werkzeug. Login checks hashes and returns a generic invalid-credentials message. Administrators are created through a local CLI command, rather than using a hardcoded account.
- **Role-based authorization:** Protected routes use a reusable `role_required()` decorator. Current roles, active status and company approval are checked against the database. Companies can only manage their own jobs and applicants; students can only view their own application history.
- **Secure resume uploads:** Validated, unencrypted PDF files (maximum 5 MB by default) are stored in `instance/uploads/` under random filenames. Only the student, administrators, and companies to which that student applied can download a resume. Files are returned as attachments, and an update without an upload retains the current resume.
- **CSRF and POST:** Flask-WTF protects every POST request, including authentication and logout. Data-changing actions submit POST forms with CSRF tokens; GET requests are reserved for reading data.
- **Data integrity:** Input validation, SQLite foreign-key enforcement and a unique job/student application index help prevent invalid or duplicate records.

Additional hardening includes environment-provided secret keys, HttpOnly and SameSite session cookies, optional Secure cookies for HTTPS, disabled debug mode, basic security headers, safe website links and safe error handling.

PDF validation checks the file structure; it is not malware scanning. Production hosting should use HTTPS, rate limiting, appropriate server configuration, and malware scanning for uploaded files.

---

## Web Routes

The application uses server-rendered Flask routes rather than a separate REST API. Data-changing actions use CSRF-protected POST requests.

### Authentication

| Method | Route | Description |
|--------|-------|-------------|
| GET | `/` | Home page |
| GET/POST | `/register` | User registration |
| GET/POST | `/login` | Login |
| POST | `/logout` | Logout |

### Student

| Method | Route | Description |
|--------|-------|-------------|
| GET | `/student_dashboard` | View and search jobs |
| GET/POST | `/student_profile` | Create/update profile |
| POST | `/apply-job/<job_id>` | Apply after server-side eligibility and deadline checks |
| GET | `/my_applications/<student_id>` | View own applications and interview details |
| GET | `/company_details/<company_id>` | View an approved, active company |
| GET | `/resume/<student_id>` | Authorized resume download (student, company or admin) |

### Company

| Method | Route | Description |
|--------|-------|-------------|
| GET | `/company_dashboard` | Company dashboard |
| GET/POST | `/company_profile` | Create/update profile |
| GET/POST | `/post-job` | Post a new job |
| GET/POST | `/edit-job/<job_id>` | Edit job |
| POST | `/delete-job/<job_id>` | Safe delete job |
| POST | `/confirm-delete/<job_id>` | Force delete job |
| POST | `/toggle-job/<job_id>` | Open/close job |
| GET | `/job-applications/<job_id>` | View applicants |
| GET | `/company/student/<student_id>` | View student profile |
| GET/POST | `/interview/<app_id>` | Schedule or reschedule a shortlisted applicant interview (job owner only) |
| POST | `/cancel-interview/<app_id>` | Cancel an interview (job owner only) |

### Admin

| Method | Route | Description |
|--------|-------|-------------|
| GET | `/admin_dashboard` | Admin overview |
| GET | `/admin/analytics` | Placement analytics and report downloads |
| GET | `/admin/export/<report>` | Download an admin-only CSV report |
| GET | `/admin/student/<user_id>` | View student details |
| GET | `/admin/company/<user_id>` | View company details |
| GET | `/admin/job/<job_id>/applications` | View job applicants |
| POST | `/admin/user/<user_id>/toggle` | Activate/deactivate user |
| POST | `/admin/company/<user_id>/approve` | Approve company |
| POST | `/admin/company/<user_id>/reject` | Reject company |
| POST | `/admin/company/<user_id>/blacklist` | Blacklist company |
| POST | `/admin/company/<user_id>/unblacklist` | Unblacklist company |
| POST | `/admin/job/<job_id>/approve` | Approve job |
| POST | `/admin/job/<job_id>/reject` | Reject job |
| POST | `/admin/student/<user_id>/blacklist` | Blacklist student |
| POST | `/admin/student/<user_id>/unblacklist` | Unblacklist student |

### Application Management

| Method | Route | Description |
|--------|-------|-------------|
| POST | `/toggle-status/<app_id>/<action>` | Update status (`shortlist` / `select` / `reject`) |

---

## Project Structure

```text
placement-portal/
├── app.py                  # Initializes Flask, database and Blueprints
├── config.py               # Loads application settings
├── models.py               # User, StudentProfile, CompanyProfile, Job, Application
├── utils.py                # Shared security checks, validation, uploads and errors
├── commands.py             # Database initialization and account CLI tools
├── reports.py              # Placement statistics and CSV report helpers
├── routes/
│   ├── __init__.py          # Exports the four Blueprints
│   ├── auth.py             # Home, registration, login and logout
│   ├── admin.py            # Admin dashboard, approvals and account management
│   ├── company.py          # Company profile, jobs and applicants
│   └── student.py          # Student profile, applications and resume downloads
├── templates/              # Jinja2 HTML templates
├── static/                 # Public assets (resumes are never served here)
├── instance/               # Created locally; NOT committed
│   ├── placement.db        # SQLite database
│   └── uploads/            # Private PDF resumes
├── .editorconfig           # Consistent four-space code indentation
├── .env.example            # Safe configuration template (copy to .env)
├── .gitignore
├── requirements.txt
├── LICENSE                 # MIT License
├── screenshots/            # Actual demo screenshots
├── ER Diagram.png          # Database entity relationship diagram
├── Placement Portal - Project Report.docx
├── Placement Portal - Project Report.pdf
└── README.md
```

The repository includes the source code, ER diagram, application screenshot gallery and technical project report. Database files, passwords, uploaded resumes and private configuration are excluded.

**Project report:** [PDF version](Placement%20Portal%20-%20Project%20Report.pdf) · [Editable Word version](Placement%20Portal%20-%20Project%20Report.docx)

---

## Limitations & Future Enhancements

### Current Limitations

- No email notifications or multi-round interview history
- No REST API support
- PDF validation is not malware detection
- Additional production hardening (HTTPS infrastructure, login rate limits, scanning, monitoring) is recommended before a public deployment

### Planned Enhancements

- [ ] Flask-Migrate for managed schema revisions
- [ ] Deployment
- [ ] Email notifications for application updates
- [ ] REST API development
- [ ] Advanced frontend with React / AJAX

---

## License

The project's original code and documentation are licensed under the MIT License. See the [LICENSE](LICENSE) file for the full terms. Third-party dependencies and assets retain their respective license terms.

---

## Author

**Pratosh Lathia**  
🎓 IIT, Madras — BS in Data Science and Applications  
🎓 Dr. S. & S. S. Gandhy Engineering College, Surat — Mechanical Engineering  
📧 [pratoshsl25@gmail.com](mailto:pratoshsl25@gmail.com)
