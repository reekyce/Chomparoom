
from getpass import getpass

from app import create_app
from app.extensions import db
from app.models.user import User


def create_admin():
    app = create_app()

    with app.app_context():
        print("\n=== Chomparoom Admin Account Creation ===\n")

        full_name = input("Full name: ").strip()
        username = input("Username: ").strip()
        email = input("Email: ").strip().lower()
        phone_number = input("Phone number (optional): ").strip() or None

        if not full_name or not username or not email:
            print("\nError: Name, username, and email are required.")
            return

        existing_user = User.query.filter(
            (User.username == username) |
            (User.email == email)
        ).first()

        if existing_user:
            print("\nError: This username or email is already registered.")
            print("Existing account:", existing_user.username)
            return

        password = getpass("Admin password: ")
        confirm_password = getpass("Confirm password: ")

        if len(password) < 12:
            print("\nError: Use a password with at least 12 characters.")
            return

        if password != confirm_password:
            print("\nError: Passwords do not match.")
            return

        admin = User(
            full_name=full_name,
            username=username,
            email=email,
            phone_number=phone_number,
            role="Admin",
            is_active=True,
            payment_billing_method="move_in_date",
            early_checkout_billing_policy="daily_prorated"
        )

        admin.set_password(password)

        try:
            db.session.add(admin)
            db.session.commit()

            print("\nAdmin account created successfully!")
            print("User ID:", admin.user_id)
            print("Username:", admin.username)
            print("Role:", admin.role)

        except Exception as error:
            db.session.rollback()
            print("\nFailed to create Admin account.")
            print("Error:", error)


if __name__ == "__main__":
    create_admin()
