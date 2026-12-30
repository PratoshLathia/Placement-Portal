import os
from pathlib import Path

from dotenv import load_dotenv


def configure_app(app):
    """Load configuration from .env or environment variables."""

    # Explicit path allows the application to run from another working directory.
    # Existing environment variables take priority over values in .env.
    load_dotenv(Path(__file__).with_name(".env"), override=False)

    # A private secret key is required to sign session cookies and CSRF tokens.
    secret_key = os.environ.get("SECRET_KEY", "")

    if len(secret_key) < 32:
        raise RuntimeError("Set SECRET_KEY to a random value of at least 32 characters in .env.")

    # Validate the configured upload limit before using it to calculate byte sizes.
    try:
        max_resume_mb = int(os.environ.get("MAX_RESUME_MB", "5"))
    except ValueError:
        raise RuntimeError("MAX_RESUME_MB must be a positive integer.") from None

    if max_resume_mb <= 0:
        raise RuntimeError("MAX_RESUME_MB must be a positive integer.")

    app.config.update(
        SQLALCHEMY_DATABASE_URI=os.environ.get("DATABASE_URL", "sqlite:///placement.db"),
        SQLALCHEMY_TRACK_MODIFICATIONS=False,
        SECRET_KEY=secret_key,
        # Protect session cookies from JavaScript access and most cross-site requests.
        SESSION_COOKIE_HTTPONLY=True,
        SESSION_COOKIE_SAMESITE="Lax",
        SESSION_COOKIE_SECURE=os.environ.get("SESSION_COOKIE_SECURE") == "1",
        # Keep uploaded resumes outside the publicly accessible static folder.
        UPLOAD_FOLDER=os.path.join(app.instance_path, "uploads"),
        MAX_RESUME_MB=max_resume_mb,
        MAX_RESUME_SIZE=max_resume_mb * 1024 * 1024,
        # Allow extra space for the multipart form fields.
        MAX_CONTENT_LENGTH=(max_resume_mb + 1) * 1024 * 1024,
    )
