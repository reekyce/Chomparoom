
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

    if request.method == "POST":

        user_id = request.form.get("user_id", type=int)
        selected_ids = request.form.getlist("permission_ids")

        # Validate Operator ID
        if not user_id:
            flash("Please select an Operator.", "danger")
            return redirect(url_for("permissions.index"))

        operator = db.session.get(User, user_id)

        if not operator or not operator.is_operator():
            flash("Invalid Operator account.", "danger")
            return redirect(url_for("permissions.index"))

        try:
            # Convert permission IDs to integers and remove duplicates
            permission_ids = set()

            for permission_id in selected_ids:
                try:
                    permission_ids.add(int(permission_id))
                except (ValueError, TypeError):
                    raise ValueError("Invalid permission selection.")

            # Check that all selected permissions exist
            valid_permissions = Permission.query.filter(
                Permission.permission_id.in_(permission_ids)
            ).all() if permission_ids else []

            if len(valid_permissions) != len(permission_ids):
                raise ValueError("One or more selected permissions do not exist.")

            # Remove old permission assignments
            UserPermission.query.filter_by(
                user_id=operator.user_id
            ).delete(synchronize_session=False)

            # Assign selected permissions
            for permission in valid_permissions:

                assignment = UserPermission(
                    user_id=operator.user_id,
                    permission_id=permission.permission_id
                )

                db.session.add(assignment)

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

        return redirect(url_for("permissions.index"))

    # ==================================================
    # LOAD DATA
    # ==================================================

    operators = User.query.filter_by(
        role="Operator"
    ).order_by(
        User.full_name.asc()
    ).all()

    permissions = Permission.query.order_by(
        Permission.permission_id.asc()
    ).all()

    return render_template(
        "permissions/index.html",
        operators=operators,
        permissions=permissions
    )
