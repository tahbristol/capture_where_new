from flask_wtf import FlaskForm
from wtforms import EmailField, PasswordField, SubmitField
from wtforms.validators import DataRequired, Email, EqualTo, Length

from capture_where.models import EMAIL_MAX


def normalize_email(value):
    return value.strip().lower() if value else value


class SignupForm(FlaskForm):
    email = EmailField(
        "Email address",
        filters=[normalize_email],
        validators=[DataRequired(), Length(max=EMAIL_MAX), Email()],
        render_kw={"autocomplete": "email"},
    )
    password = PasswordField(
        "Password",
        validators=[DataRequired(), Length(min=10, max=128)],
        render_kw={"autocomplete": "new-password"},
    )
    password_confirmation = PasswordField(
        "Confirm password",
        validators=[DataRequired(), EqualTo("password", "Passwords must match.")],
        render_kw={"autocomplete": "new-password"},
    )
    submit = SubmitField("Sign up")


class LoginForm(FlaskForm):
    email = EmailField(
        "Email address",
        filters=[normalize_email],
        validators=[DataRequired(), Length(max=EMAIL_MAX), Email()],
        render_kw={"autocomplete": "email"},
    )
    password = PasswordField(
        "Password",
        validators=[DataRequired(), Length(max=128)],
        render_kw={"autocomplete": "current-password"},
    )
    submit = SubmitField("Log in")
