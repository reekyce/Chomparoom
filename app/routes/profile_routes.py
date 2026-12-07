from flask import Blueprint, render_template, abort
from flask_login import login_required

profile_bp = Blueprint("profile", __name__, url_prefix="/profile")


@profile_bp.route("/<int:member_id>")
@login_required
def view_profile(member_id):

    if member_id == 1:
        return render_template("dara_profile.html")

    abort(404)