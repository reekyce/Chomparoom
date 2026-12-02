
from flask import (
    Blueprint,
    render_template,
    request,
    redirect,
    url_for,
    flash
)
from flask_login import login_required

from app.extensions import db
from app.models.user import User
from app.models.permission import Permission
from app.models.user_permission import UserPermission
from app.utils.decorators import admin_required


permission_bp = Blueprint(
    "permissions",
    __name__,
    url_prefix="/permissions"
)


# ==================================================
# PERMISSION MANAGEMENT
# ==================================================

@permission_bp.route("/", methods=["GET", "POST"])
@login_required
@admin_required
def index():

    # ==================================================
    # SAVE OPERATOR PERMISSIONS
    # ==================================================

    if request.method == "POST":

        user_id = request.form.get("user_id", type=int)
        selected_ids = request.form.getlist("permission_ids")

        if not user_id:
            flash("Please select an Operator.", "danger")
            return redirect(url_for("permissions.index"))

        operator = db.session.get(User, user_id)

        if not operator or not operator.is_operator():
            flash("Invalid Operator account.", "danger")
            return redirect(url_for("permissions.index"))

        try:
            permission_ids = set()

            for permission_id in selected_ids:
                try:
                    permission_ids.add(int(permission_id))
                except (ValueError, TypeError):
                    raise ValueError("Invalid permission selection.")

            valid_permissions = (
                Permission.query.filter(
                    Permission.permission_id.in_(permission_ids)
                ).all()
                if permission_ids else []
            )

            if len(valid_permissions) != len(permission_ids):
                raise ValueError(
                    "One or more selected permissions do not exist."
                )

            # Delete only this Operator's previous assignments.
            UserPermission.query.filter_by(
                user_id=operator.user_id
            ).delete(synchronize_session=False)

            # Save only the permissions selected for this Operator.
            assignments = [
                UserPermission(
                    user_id=operator.user_id,
                    permission_id=permission.permission_id
                )
                for permission in valid_permissions
            ]

            if assignments:
                db.session.add_all(assignments)

            db.session.commit()

            flash(
                f"Permissions updated successfully for {operator.full_name}.",
                "success"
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

        return redirect(
            url_for("permissions.index", user_id=operator.user_id)
        )

    # ==================================================
    # LOAD OPERATORS
    # ==================================================

    operators = User.query.filter_by(
        role="Operator"
    ).order_by(
        User.full_name.asc()
    ).all()

    # Get selected Operator from URL.
    selected_user_id = request.args.get("user_id", type=int)

    user = None

    if selected_user_id:
        user = next(
            (
                operator for operator in operators
                if operator.user_id == selected_user_id
            ),
            None
        )

        if user is None:
            flash("Selected Operator was not found.", "danger")

    # If no Operator is selected, select the first one.
    if user is None and operators:
        user = operators[0]

    # ==================================================
    # LOAD PERMISSIONS
    # ==================================================

    permissions = Permission.query.order_by(
        Permission.permission_id.asc()
    ).all()

    # Load assignments belonging only to the selected Operator.
    assigned_ids = set()

    if user:
        assigned_ids = {
            assignment.permission_id
            for assignment in UserPermission.query.filter_by(
                user_id=user.user_id
            ).all()
        }

    return render_template(
        "permissions/index.html",
        operators=operators,
        user=user,
        permissions=permissions,
        assigned_ids=assigned_ids
    )
