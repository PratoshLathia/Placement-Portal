"""Route modules grouped by user role."""


# Expose the Blueprints here so app.py can import them from one place.
from .auth import auth_bp
from .admin import admin_bp
from .company import company_bp
from .student import student_bp
