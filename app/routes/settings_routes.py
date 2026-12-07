
from flask import Blueprint, render_template, abort
from flask_login import login_required, current_user


settings_bp = Blueprint(
    "settings",
    __name__,
    url_prefix="/settings"
)


def admin_required():
    if not current_user.is_admin():
        abort(403)


# System Settings Dashboard
@settings_bp.route("/")
@login_required
def index():
    admin_required()
    return render_template("settings/index.html")


# Date & Time Settings
@settings_bp.route("/date-time")
@login_required
def date_time():
    admin_required()
    return render_template("settings/date_time.html")


# Backup & Restore
@settings_bp.route("/backup")
@login_required
def backup():
    admin_required()
    return render_template("settings/backup.html")


# About System
@settings_bp.route("/about")
@login_required
def about():
    admin_required()
    return render_template("settings/about.html")
