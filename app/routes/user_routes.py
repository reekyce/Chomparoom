
from flask import (
    Blueprint,
    render_template,
    redirect,
    url_for,
    flash,
    request
)
from flask_login import login_required

from app.extensions import db
from app.models.user import User
from app.models.permission import Permission
from app.models.user_permission import UserPermission
from app.forms.user_forms import AddUserForm, EditUserForm
from app.services.user_service import UserService
from app.utils.decorators import admin_required


users_bp = Blueprint(
    "users",
    __name__,
    url_prefix="/users"
)


# --------------------------------------------------
# USER LIST
# --------------------------------------------------

@users_bp.route("/")
@login_required
@admin_required
def list_users():

    search = request.args.get("search", "").strip()
    status = request.args.get("status", "").strip()

    users = UserService.get_all_users(
        search=search,
        status=status
    )

    return render_template(
        "users/list.html",
        users=users,
        search=search,
        status=status
    )


# --------------------------------------------------
# ADD USER
# --------------------------------------------------

@users_bp.route("/add", methods=["GET", "POST"])
@login_required
@admin_required
def add_user():

    form = AddUserForm()

    if form.validate_on_submit():

        success, result = UserService.create_user(form)

        if success:
            flash(
                "Operator account created successfully.",
                "success"
            )

            return redirect(
                url_for("users.list_users")
            )

        flash(result, "danger")

    return render_template(
        "users/add.html",
        form=form
    )


# --------------------------------------------------
# USER DETAILS
# --------------------------------------------------

@users_bp.route("/<int:user_id>")
@login_required
@admin_required
def view_user(user_id):

    user = UserService.get_user_by_id(user_id)

    if not user:
        flash("Operator account not found.", "danger")

        return redirect(
            url_for("users.list_users")
        )

    permissions = UserService.get_user_permissions(user)

    return render_template(
        "users/detail.html",
        user=user,
        permissions=permissions
    )


# --------------------------------------------------
# EDIT USER
# --------------------------------------------------

@users_bp.route("/<int:user_id>/edit", methods=["GET", "POST"])
@login_required
@admin_required
def edit_user(user_id):

    user = UserService.get_user_by_id(user_id)

    if not user:
        flash("Operator account not found.", "danger")

        return redirect(
            url_for("users.list_users")
        )

    form = EditUserForm(
        original_user=user,
        obj=user
    )

    if form.validate_on_submit():

        success, result = UserService.update_user(
            user,
            form
        )

        if success:
            flash(
                "Operator account updated successfully.",
                "success"
            )

            return redirect(
                url_for(
                    "users.view_user",
                    user_id=user.user_id
                )
            )

        flash(result, "danger")

    return render_template(
        "users/edit.html",
        form=form,
        user=user
    )


# --------------------------------------------------
# ACTIVATE / DEACTIVATE USER
# --------------------------------------------------

@users_bp.route(
    "/<int:user_id>/toggle-status",
    methods=["POST"]
)
@login_required
@admin_required
def toggle_user_status(user_id):

    user = UserService.get_user_by_id(user_id)

    if not user:
        flash("Operator account not found.", "danger")

        return redirect(
            url_for("users.list_users")
        )

    success, message = UserService.toggle_user_status(user)

    flash(
        message,
        "success" if success else "danger"
    )

    return redirect(
        request.referrer or url_for("users.list_users")
    )



# --------------------------------------------------
# MANAGE USER PERMISSIONS
# --------------------------------------------------

@users_bp.route(
    "/<int:user_id>/permissions",
    methods=["GET", "POST"]
)
@login_required
@admin_required
def manage_permissions(user_id):

    user = UserService.get_user_by_id(user_id)

    if not user:
        flash("Operator account not found.", "danger")
        return redirect(url_for("users.list_users"))

    if not user.is_operator():
        flash("Permissions can only be assigned to Operators.", "danger")
        return redirect(url_for("users.list_users"))

    if request.method == "POST":

        selected_ids = request.form.getlist("permission_ids")

        try:
            # Validate permission IDs.
            permission_ids = set()

            for permission_id in selected_ids:
                try:
                    permission_ids.add(int(permission_id))
                except (ValueError, TypeError):
                    raise ValueError("Invalid permission selection.")

            # Confirm all selected permissions exist.
            selected_permissions = (
                Permission.query.filter(
                    Permission.permission_id.in_(permission_ids)
                ).all()
                if permission_ids else []
            )

            if len(selected_permissions) != len(permission_ids):
                raise ValueError(
                    "One or more selected permissions do not exist."
                )

            # Remove previous assignments.
            UserPermission.query.filter_by(
                user_id=user.user_id
            ).delete(synchronize_session=False)

            # Save new assignments.
            assignments = [
                UserPermission(
                    user_id=user.user_id,
                    permission_id=permission.permission_id
                )
                for permission in selected_permissions
            ]

            if assignments:
                db.session.add_all(assignments)

            db.session.commit()

            flash(
                f"Permissions updated successfully for {user.full_name}.",
                "success"
            )

            return redirect(
                url_for("users.view_user", user_id=user.user_id)
            )

        except ValueError as error:
            db.session.rollback()
            flash(str(error), "danger")

        except Exception:
            db.session.rollback()
            flash(
                "Unable to update permissions. Please try again.",
                "danger"
            )

    # Load all permission definitions.
    permissions = Permission.query.order_by(
        Permission.permission_name.asc()
    ).all()

    # Load permissions already assigned to this Operator.
    assigned_ids = {
        assignment.permission_id
        for assignment in UserPermission.query.filter_by(
            user_id=user.user_id
        ).all()
    }

    # Group permissions by their name prefix.
    category_labels = {
        "room": "Room Management",
        "tenant": "Tenant Management",
        "booking": "Booking Management",
        "payment": "Payment Management",
        "invoice": "Invoice Management",
        "invoice_template": "Invoice Template Management",
        "expense": "Expense Management",
        "utility": "Utility Management",
        "report": "Report Management",
        "settings": "System Settings"
    }

    permission_groups = {}

    for permission in permissions:

        name_parts = permission.permission_name.split("_", 1)

        prefix = name_parts[0] if name_parts else "other"

        # Handle invoice_template separately.
        if permission.permission_name.startswith("invoice_template_"):
            prefix = "invoice_template"

        category = category_labels.get(
            prefix,
            "Other Permissions"
        )

        permission_groups.setdefault(category, []).append(permission)

    return render_template(
        "users/manage_permissions.html",
        user=user,
        permissions=permissions,
        assigned_ids=assigned_ids,
        permission_groups=permission_groups
    )


# --------------------------------------------------
# DELETE USER
# --------------------------------------------------

@users_bp.route(
    "/<int:user_id>/delete",
    methods=["POST"]
)
@login_required
@admin_required
def delete_user(user_id):

    user = UserService.get_user_by_id(user_id)

    if not user:
        flash("Operator account not found.", "danger")

        return redirect(
            url_for("users.list_users")
        )

    success, message = UserService.delete_user(user)

    flash(
        message,
        "success" if success else "danger"
    )

    return redirect(
        url_for("users.list_users")
    )
