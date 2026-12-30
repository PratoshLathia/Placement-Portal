import click
from flask.cli import with_appcontext
from werkzeug.security import generate_password_hash

from models import db, User
from utils import find_user_by_email, valid_email, valid_password


@click.command("init-db")
@with_appcontext
def init_db_command():
    """Create the database tables if they do not already exist."""

    db.create_all()
    click.echo("Database initialized.")


def validate_password(password):
    if not valid_password(password):
        raise click.ClickException("Password must contain 8 to 128 characters.")


@click.command("create-admin")
@click.option("--email", prompt=True)
@click.password_option()
@with_appcontext
def create_admin(email, password):
    """Create an admin account with a chosen password, never a default password."""

    # Initialize the database if needed and normalize the administrator email.
    db.create_all()
    email = email.strip().lower()
    validate_password(password)

    if not valid_email(email):
        raise click.ClickException("Enter a valid email address.")

    if find_user_by_email(email):
        raise click.ClickException("Email already registered; use reset-password for an existing account.")

    # Save the password hash rather than the original password.
    db.session.add(
        User(
            name="admin", email=email, password=generate_password_hash(password),
            role="admin", is_approved=True
        )
    )
    db.session.commit()

    click.echo("Admin account created.")


@click.command("reset-password")
@click.argument("email")
@click.password_option()
@with_appcontext
def reset_password(email, password):
    """Reset any account password locally, including the administrator."""

    validate_password(password)
    user = find_user_by_email(email)

    if user is None:
        raise click.ClickException("Account not found.")

    # Replace the old hash so the account can log in with the new password.
    user.password = generate_password_hash(password)
    db.session.commit()

    click.echo("Password updated.")
