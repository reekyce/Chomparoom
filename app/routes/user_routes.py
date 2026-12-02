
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

        return redirect(
            url_for("users.list_users")
        )

    permissions = Permission.query.order_by(
        Permission.permission_name.asc()
    ).all()

    assigned_ids = {
        assignment.permission_id
        for assignment in UserPermission.query.filter_by(
            user_id=user.user_id
        ).all()
    }

    if request.method == "POST":

        selected_ids = request.form.getlist(
            "permissions"
        )

        success, message = UserService.update_user_permissions(
            user,
            selected_ids
        )

        flash(
            message,
            "success" if success else "danger"
        )

        if success:
            return redirect(
                url_for(
                    "users.manage_permissions",
                    user_id=user.user_id
                )
            )

    return render_template(
        "permissions/index.html",
        user=user,
        permissions=permissions,
        assigned_ids=assigned_ids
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
