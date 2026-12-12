
from flask import (
    Blueprint,
    render_template,
    request,
    redirect,
    url_for,
    flash
)
from flask_login import login_required
from sqlalchemy import func

from app.extensions import db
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

@permission_bp.route("/")
@login_required
@admin_required
def index():

    permissions = Permission.query.order_by(
        Permission.permission_id.asc()
    ).all()

    return render_template(
        "permissions/index.html",
        permissions=permissions
    )


# ==================================================
# ADD PERMISSION
# ==================================================

@permission_bp.route("/add", methods=["GET", "POST"])
@login_required
@admin_required
def add():

    if request.method == "POST":

        permission_name = request.form.get(
            "permission_name", ""
        ).strip()

        description = request.form.get(
            "description", ""
        ).strip()

        if not permission_name:
            flash("Permission name is required.", "danger")
            return render_template("permissions/add.html")

        if len(permission_name) > 100:
            flash("Permission name cannot exceed 100 characters.", "danger")
            return render_template("permissions/add.html")

        if len(description) > 255:
            flash("Description cannot exceed 255 characters.", "danger")
            return render_template("permissions/add.html")

        existing = Permission.query.filter(
            func.lower(Permission.permission_name) ==
            permission_name.lower()
        ).first()

        if existing:
            flash("This permission already exists.", "warning")
            return render_template("permissions/add.html")

        try:
            permission = Permission(
                permission_name=permission_name,
                description=description or None
            )

            db.session.add(permission)
            db.session.commit()

            flash("Permission created successfully.", "success")

            return redirect(url_for("permissions.index"))

        except Exception:
            db.session.rollback()
            flash("Unable to create permission.", "danger")

    return render_template("permissions/add.html")


# ==================================================
# EDIT PERMISSION
# ==================================================

@permission_bp.route(
    "/edit/<int:permission_id>",
    methods=["GET", "POST"]
)
@login_required
@admin_required
def edit(permission_id):

    permission = db.session.get(
        Permission,
        permission_id
    )

    if not permission:
        flash("Permission not found.", "danger")
        return redirect(url_for("permissions.index"))

    if request.method == "POST":

        permission_name = request.form.get(
            "permission_name", ""
        ).strip()

        description = request.form.get(
            "description", ""
        ).strip()

        if not permission_name:
            flash("Permission name is required.", "danger")

        elif len(permission_name) > 100:
            flash("Permission name cannot exceed 100 characters.", "danger")

        elif len(description) > 255:
            flash("Description cannot exceed 255 characters.", "danger")

        else:

            existing = Permission.query.filter(
                func.lower(Permission.permission_name) ==
                permission_name.lower(),
                Permission.permission_id != permission_id
            ).first()

            if existing:
                flash("This permission name already exists.", "warning")

            else:
                try:
                    permission.permission_name = permission_name
                    permission.description = description or None

                    db.session.commit()

                    flash("Permission updated successfully.", "success")

                    return redirect(url_for("permissions.index"))

                except Exception:
                    db.session.rollback()
                    flash("Unable to update permission.", "danger")

    return render_template(
        "permissions/edit.html",
        permission=permission
    )


# ==================================================
# DELETE PERMISSION
# ==================================================

@permission_bp.route(
    "/delete/<int:permission_id>",
    methods=["POST"]
)
@login_required
@admin_required
def delete(permission_id):

    permission = db.session.get(
        Permission,
        permission_id
    )

    if not permission:
        flash("Permission not found.", "danger")
        return redirect(url_for("permissions.index"))

    try:
        # Remove operator assignments first.
        UserPermission.query.filter_by(
            permission_id=permission_id
        ).delete(synchronize_session=False)

        db.session.delete(permission)
        db.session.commit()

        flash("Permission deleted successfully.", "success")

    except Exception:
        db.session.rollback()
        flash("Unable to delete permission.", "danger")

    return redirect(url_for("permissions.index"))
