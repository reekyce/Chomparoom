
from sqlalchemy.exc import IntegrityError, SQLAlchemyError

from app.extensions import db
from app.models.user import User
from app.models.user_permission import UserPermission


class UserService:
    """Business logic for Admin User Management."""

    ALLOWED_BILLING_METHODS = {
        "calendar_month",
        "move_in_date"
    }

    ALLOWED_EARLY_CHECKOUT_POLICIES = {
        "daily_prorated",
        "full_monthly"
    }

    @staticmethod
    def get_all_users(search=None, status=None):
        """Return users with optional search and status filters."""

        query = User.query.filter(
            User.role == "Operator"
        )

        if search:
            keyword = f"%{search.strip()}%"

            query = query.filter(
                db.or_(
                    User.full_name.ilike(keyword),
                    User.username.ilike(keyword),
                    User.email.ilike(keyword),
                    User.phone_number.ilike(keyword),
                    User.telegram_username.ilike(keyword)
                )
            )

        if status == "active":
            query = query.filter(User.is_active.is_(True))

        elif status == "inactive":
            query = query.filter(User.is_active.is_(False))

        return query.order_by(
            User.created_at.desc()
        ).all()

    @staticmethod
    def get_user_by_id(user_id):
        """Get an Operator by ID."""

        return User.query.filter_by(
            user_id=user_id,
            role="Operator"
        ).first()

    @staticmethod
    def create_user(form):
        """Create a new Operator account."""

        if form.payment_billing_method.data not in (
            UserService.ALLOWED_BILLING_METHODS
        ):
            return False, "Invalid payment billing method."

        if form.early_checkout_billing_policy.data not in (
            UserService.ALLOWED_EARLY_CHECKOUT_POLICIES
        ):
            return False, "Invalid early checkout billing policy."

        user = User(
            full_name=form.full_name.data.strip(),
            username=form.username.data.strip(),
            email=form.email.data.strip().lower(),
            phone_number=(
                form.phone_number.data.strip()
                if form.phone_number.data
                else None
            ),
            telegram_username=(
                form.telegram_username.data.strip().lstrip("@")
                if form.telegram_username.data
                else None
            ),
            role="Operator",
            payment_billing_method=form.payment_billing_method.data,
            early_checkout_billing_policy=(
                form.early_checkout_billing_policy.data
            ),
            is_active=bool(form.is_active.data)
        )

        user.set_password(form.password.data)

        try:
            db.session.add(user)
            db.session.commit()

            return True, user

        except IntegrityError:
            db.session.rollback()

            return False, (
                "Username, email, or another unique value "
                "is already registered."
            )

        except SQLAlchemyError:
            db.session.rollback()

            return False, "Unable to create the Operator account."

    @staticmethod
    def update_user(user, form):
        """Update an existing Operator account."""

        if not user or user.role != "Operator":
            return False, "Operator account not found."

        if form.payment_billing_method.data not in (
            UserService.ALLOWED_BILLING_METHODS
        ):
            return False, "Invalid payment billing method."

        if form.early_checkout_billing_policy.data not in (
            UserService.ALLOWED_EARLY_CHECKOUT_POLICIES
        ):
            return False, "Invalid early checkout billing policy."

        user.full_name = form.full_name.data.strip()
        user.username = form.username.data.strip()
        user.email = form.email.data.strip().lower()

        user.phone_number = (
            form.phone_number.data.strip()
            if form.phone_number.data
            else None
        )

        user.telegram_username = (
            form.telegram_username.data.strip().lstrip("@")
            if form.telegram_username.data
            else None
        )

        user.payment_billing_method = (
            form.payment_billing_method.data
        )

        user.early_checkout_billing_policy = (
            form.early_checkout_billing_policy.data
        )

        user.is_active = bool(form.is_active.data)

        # Change password only when a new password is provided.
        if form.password.data:
            user.set_password(form.password.data)

        try:
            db.session.commit()

            return True, user

        except IntegrityError:
            db.session.rollback()

            return False, (
                "Username, email, or another unique value "
                "is already registered."
            )

        except SQLAlchemyError:
            db.session.rollback()

            return False, "Unable to update the Operator account."

    @staticmethod
    def toggle_user_status(user):
        """Activate or deactivate an Operator account."""

        if not user or user.role != "Operator":
            return False, "Operator account not found."

        user.is_active = not user.is_active

        try:
            db.session.commit()

            status = "activated" if user.is_active else "deactivated"

            return True, f"Operator account {status} successfully."

        except SQLAlchemyError:
            db.session.rollback()

            return False, "Unable to change the account status."

    @staticmethod
    def get_user_permissions(user):
        """Return all permissions assigned to an Operator."""

        if not user or user.role != "Operator":
            return []

        return [
            assignment.permission
            for assignment in user.permission_assignments.all()
        ]

    @staticmethod
    def update_user_permissions(user, permission_ids):
        """Replace an Operator's assigned permissions."""

        if not user or user.role != "Operator":
            return False, "Operator account not found."

        try:
            selected_ids = {
                int(permission_id)
                for permission_id in permission_ids
            }

            UserPermission.query.filter_by(
                user_id=user.user_id
            ).delete(synchronize_session=False)

            for permission_id in selected_ids:
                assignment = UserPermission(
                    user_id=user.user_id,
                    permission_id=permission_id
                )

                db.session.add(assignment)

            db.session.commit()

            return True, "Permissions updated successfully."

        except (ValueError, TypeError):
            db.session.rollback()

            return False, "Invalid permission selection."

        except SQLAlchemyError:
            db.session.rollback()

            return False, "Unable to update Operator permissions."

    @staticmethod
    def delete_user(user):
        """Delete an Operator only when no dependent records exist."""

        if not user or user.role != "Operator":
            return False, "Operator account not found."

        # Check for related business records before deleting.
        protected_relationships = [
            "rooms",
            "tenants",
            "bookings",
            "payments",
            "notifications",
        ]

        for relationship_name in protected_relationships:
            if hasattr(user, relationship_name):
                relationship = getattr(user, relationship_name)

                if relationship is not None and relationship.first():
                    return False, (
                        "This Operator has existing business records. "
                        "Deactivate the account instead of deleting it."
                    )

        try:
            UserPermission.query.filter_by(
                user_id=user.user_id
            ).delete(synchronize_session=False)

            db.session.delete(user)
            db.session.commit()

            return True, "Operator account deleted successfully."

        except SQLAlchemyError:
            db.session.rollback()

            return False, (
                "Unable to delete this account. "
                "It may have related records."
            )
