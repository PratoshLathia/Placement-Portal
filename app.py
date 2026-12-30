from flask import Flask
from flask_wtf.csrf import CSRFProtect, CSRFError
from sqlalchemy.exc import SQLAlchemyError
from werkzeug.exceptions import HTTPException

from config import configure_app
from models import db
from routes import auth_bp, admin_bp, company_bp, student_bp
from commands import init_db_command, create_admin, reset_password
from utils import (
    load_current_user, security_headers, safe_website,
    csrf_error, http_error, database_error, internal_error, deadline_status,
)


# Create the Flask application, then load its settings before initializing extensions.
app = Flask(__name__)
configure_app(app)

# Connect the database and require a valid CSRF token on submitted forms.
db.init_app(app)
csrf = CSRFProtect(app)

# Blueprints connect each group of routes to the application.
app.register_blueprint(auth_bp)
app.register_blueprint(admin_bp)
app.register_blueprint(company_bp)
app.register_blueprint(student_bp)

# Shared security, error handling and template helpers.
app.before_request(load_current_user)
app.after_request(security_headers)
app.add_template_filter(safe_website)
app.add_template_filter(deadline_status)
app.register_error_handler(CSRFError, csrf_error)
app.register_error_handler(HTTPException, http_error)
app.register_error_handler(SQLAlchemyError, database_error)
app.register_error_handler(500, internal_error)

# Register database and account-management commands.
app.cli.add_command(init_db_command)
app.cli.add_command(create_admin)
app.cli.add_command(reset_password)


if __name__ == "__main__":
    # Create missing tables when the application is started directly.
    with app.app_context():
        db.create_all()

    app.run(debug=False)
