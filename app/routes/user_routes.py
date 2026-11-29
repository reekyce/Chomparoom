
from flask import Blueprint, render_template
from flask_login import login_required

from app.models.user import User
from app.utils.decorators import admin_required


users_bp = Blueprint(
    "users",
    __name__,
    url_prefix="/users"
)


@users_bp.route("/")
@login_required
@admin_required
def list_users():

    users = User.query.order_by(
        User.created_at.desc()
    ).all()

    return render_template(
        "users/list.html",
        users=users
    )
