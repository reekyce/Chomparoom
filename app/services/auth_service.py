
from sqlalchemy import func
from sqlalchemy.exc import IntegrityError

from app.extensions import db
from app.models.user import User


def authenticate_user(username, password):
    user = User.query.filter(
        func.lower(User.username) == username.lower()
    ).first()

    if user and user.is_active and user.check_password(password):
        return user

    return None


def create_user(username, email, full_name, password, role="Operator"):
    username = username.strip()
    email = email.strip().lower()
    full_name = full_name.strip()

    if not all([username, email, full_name, password]):
        return None, "All fields are required."

    if len(password) < 8:
        return None, "Password must be at least 8 characters."

    if role not in ["Admin", "Operator"]:
        return None, "Invalid user role."

    existing_username = User.query.filter(
        func.lower(User.username) == username.lower()
    ).first()

    if existing_username:
        return None, "Username already exists."

    existing_email = User.query.filter(
        func.lower(User.email) == email.lower()
    ).first()

    if existing_email:
        return None, "Email already exists."

    user = User(
        username=username,
        email=email,
        full_name=full_name,
        role=role
    )

    user.set_password(password)

    try:
        db.session.add(user)
        db.session.commit()
        return user, "Account created successfully."

    except IntegrityError:
        db.session.rollback()
        return None, "Username or email already exists."
