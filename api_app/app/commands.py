import click

from sqlalchemy import select
from sqlalchemy.exc import IntegrityError

from .extensions import db
from .models import Employee


def register_commands(app):

    @app.cli.command("create-user")
    @click.option("--name", prompt="Full name")
    @click.option("--email", prompt="Email")
    @click.option(
        "--role",
        type=click.Choice(["Admin", "Employee"]),
        default="Employee",
        show_default=True
    )
    @click.password_option()
    def create_user(name, email, role, password):
        name = name.strip()
        email = email.strip().lower()

        if not name or len(name) > 150:
            raise click.ClickException(
                "Full name must contain 1 to 150 characters."
            )

        if (
            len(email) > 255
            or email.count("@") != 1
            or not all(email.split("@"))
            or any(char.isspace() for char in email)
        ):
            raise click.ClickException(
                "Enter a valid email address."
            )

        if len(password) < 8:
            raise click.ClickException(
                "Password must contain at least 8 characters."
            )

        existing_user = db.session.scalar(
            select(Employee).where(Employee.email == email)
        )

        if existing_user:
            raise click.ClickException(
                "An account with this email already exists."
            )

        employee = Employee(
            full_name=name,
            email=email,
            role=role,
            is_active=True
        )

        employee.set_password(password)

        try:
            db.session.add(employee)
            db.session.commit()

        except IntegrityError:
            db.session.rollback()

            raise click.ClickException(
                "Account could not be created."
            )

        click.echo(
            f"{role} account created successfully. "
            f"User ID: {employee.id}"
        )