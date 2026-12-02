
from flask_wtf import FlaskForm
from wtforms import (
    StringField,
    PasswordField,
    SelectField,
    BooleanField,
    SubmitField
)
from wtforms.validators import (
    DataRequired,
    Email,
    Length,
    Optional,
    EqualTo,
    ValidationError
)

from app.models.user import User


class UserForm(FlaskForm):
    """
    Form for creating and editing Operator accounts.
    Admin accounts cannot be created through this form.
    """

    full_name = StringField(
        "Full Name",
        validators=[
            DataRequired(message="Full name is required."),
            Length(
                min=2,
                max=150,
                message="Full name must be between 2 and 150 characters."
            )
        ]
    )

    username = StringField(
        "Username",
        validators=[
            DataRequired(message="Username is required."),
            Length(
                min=3,
                max=80,
                message="Username must be between 3 and 80 characters."
            )
        ]
    )

    email = StringField(
        "Email",
        validators=[
            DataRequired(message="Email is required."),
            Email(message="Please enter a valid email address."),
            Length(max=120)
        ]
    )

    phone_number = StringField(
        "Phone Number",
        validators=[
            Optional(),
            Length(max=20)
        ]
    )

    telegram_username = StringField(
        "Telegram Username",
        validators=[
            Optional(),
            Length(max=50)
        ]
    )

    payment_billing_method = SelectField(
        "Payment Billing Method",
        choices=[
            ("calendar_month", "Calendar Month Billing"),
            ("move_in_date", "Move-in Date Billing")
        ],
        validators=[
            DataRequired(message="Please select a billing method.")
        ]
    )

    is_active = BooleanField(
        "Active",
        default=True
    )

    submit = SubmitField("Save User")

    def __init__(self, original_user=None, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.original_user = original_user

    def validate_username(self, field):
        username = field.data.strip()

        existing_user = User.query.filter(
            User.username == username
        ).first()

        if existing_user and (
            self.original_user is None
            or existing_user.user_id != self.original_user.user_id
        ):
            raise ValidationError(
                "This username is already registered."
            )

    def validate_email(self, field):
        email = field.data.strip().lower()

        existing_user = User.query.filter(
            User.email == email
        ).first()

        if existing_user and (
            self.original_user is None
            or existing_user.user_id != self.original_user.user_id
        ):
            raise ValidationError(
                "This email address is already registered."
            )

    def validate_telegram_username(self, field):
        if field.data:
            field.data = field.data.strip().lstrip("@")

    def validate_username(self, field):
        field.data = field.data.strip()

        existing_user = User.query.filter(
            User.username == field.data
        ).first()

        if existing_user and (
            self.original_user is None
            or existing_user.user_id != self.original_user.user_id
        ):
            raise ValidationError(
                "This username is already registered."
            )

    def validate_email(self, field):
        field.data = field.data.strip().lower()

        existing_user = User.query.filter(
            User.email == field.data
        ).first()

        if existing_user and (
            self.original_user is None
            or existing_user.user_id != self.original_user.user_id
        ):
            raise ValidationError(
                "This email address is already registered."
            )


class AddUserForm(UserForm):
    """Form for creating a new Operator."""

    password = PasswordField(
        "Password",
        validators=[
            DataRequired(message="Password is required."),
            Length(
                min=8,
                max=128,
                message="Password must contain at least 8 characters."
            )
        ]
    )

    confirm_password = PasswordField(
        "Confirm Password",
        validators=[
            DataRequired(message="Please confirm the password."),
            EqualTo(
                "password",
                message="Passwords do not match."
            )
        ]
    )


class EditUserForm(UserForm):
    """Form for editing an existing Operator."""

    password = PasswordField(
        "New Password",
        validators=[
            Optional(),
            Length(
                min=8,
                max=128,
                message="Password must contain at least 8 characters."
            )
        ]
    )

    confirm_password = PasswordField(
        "Confirm New Password",
        validators=[
            Optional(),
            EqualTo(
                "password",
                message="Passwords do not match."
            )
        ]
    )
