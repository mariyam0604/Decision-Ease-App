from flask_wtf import FlaskForm
from wtforms import BooleanField, PasswordField, StringField
from wtforms.validators import (
    DataRequired,
    Email,
    EqualTo,
    Length,
    ValidationError,
)

COMMON_PASSWORDS = {
    "password", "password1", "12345678", "123456789", "1234567890",
    "qwertyuiop", "iloveyou1", "11111111", "abc12345", "password123",
}


def strong_enough(_form, field):
    value = field.data or ""
    if value.lower() in COMMON_PASSWORDS:
        raise ValidationError("That password is too common. Please choose another.")
    if value.isdigit() or value.isalpha():
        raise ValidationError("Mix letters with numbers or symbols.")


class RegisterForm(FlaskForm):
    display_name = StringField(
        "What should we call you?",
        validators=[DataRequired(), Length(min=1, max=60)],
    )
    email = StringField(
        "Email",
        validators=[DataRequired(), Email(), Length(max=254)],
    )
    password = PasswordField(
        "Password",
        validators=[
            DataRequired(),
            Length(min=10, max=128, message="Use at least 10 characters."),
            strong_enough,
        ],
    )
    confirm = PasswordField(
        "Confirm password",
        validators=[DataRequired(), EqualTo("password", message="Passwords don't match.")],
    )


class LoginForm(FlaskForm):
    email = StringField("Email", validators=[DataRequired(), Length(max=254)])
    password = PasswordField("Password", validators=[DataRequired(), Length(max=128)])
    remember = BooleanField("Keep me logged in on this device")


class DeleteAccountForm(FlaskForm):
    password = PasswordField("Confirm with your password", validators=[DataRequired()])


NEW_PASSWORD_RULES = [
    DataRequired(),
    Length(min=10, max=128, message="Use at least 10 characters."),
    strong_enough,
]


class ForgotPasswordForm(FlaskForm):
    email = StringField("Email", validators=[DataRequired(), Length(max=254)])


class ResetPasswordForm(FlaskForm):
    password = PasswordField("New password", validators=NEW_PASSWORD_RULES)
    confirm = PasswordField("Confirm new password",
                            validators=[DataRequired(), EqualTo("password", message="Passwords don't match.")])


class ChangePasswordForm(FlaskForm):
    current = PasswordField("Current password", validators=[DataRequired(), Length(max=128)])
    password = PasswordField("New password", validators=NEW_PASSWORD_RULES)
    confirm = PasswordField("Confirm new password",
                            validators=[DataRequired(), EqualTo("password", message="Passwords don't match.")])
