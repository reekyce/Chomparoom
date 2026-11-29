
from datetime import datetime, timezone

from flask_login import UserMixin
from werkzeug.security import generate_password_hash, check_password_hash

from app.extensions import db, login_manager


class User(UserMixin, db.Model):
    __tablename__ = "users"

    user_id = db.Column(
        db.Integer,
        primary_key=True
    )

    username = db.Column(
        db.String(80),
        unique=True,
        nullable=False
    )

    email = db.Column(
        db.String(120),
        unique=True,
        nullable=False
    )

    full_name = db.Column(
        db.String(150),
        nullable=False
    )

    password_hash = db.Column(
        db.String(255),
        nullable=False
    )

    # Available roles: Admin and Operator
    role = db.Column(
        db.String(20),
        nullable=False,
        default="Operator"
    )

    is_active = db.Column(
        db.Boolean,
        nullable=False,
        default=True
    )

    created_at = db.Column(
        db.DateTime,
        nullable=False,
        default=lambda: datetime.now(timezone.utc)
    )

    # Set user password securely
    def set_password(self, password):
        self.password_hash = generate_password_hash(password)

    # Check user password
    def check_password(self, password):
        return check_password_hash(
            self.password_hash,
            password
        )

    # Check user role
    def is_admin(self):
        return self.role == "Admin"

    def is_operator(self):
        return self.role == "Operator"

    # Flask-Login user ID
    def get_id(self):
        return str(self.user_id)

    def __repr__(self):
        return f"<User {self.username}>"


# Load user for Flask-Login
@login_manager.user_loader
def load_user(user_id):
    try:
        return db.session.get(User, int(user_id))
    except (ValueError, TypeError):
        return None
