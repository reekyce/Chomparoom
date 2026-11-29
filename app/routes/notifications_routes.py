
from flask import Blueprint, render_template, redirect, url_for, flash
from flask_login import login_required, current_user

from app.services.notification_service import (
    get_user_notifications,
    get_unread_count,
    mark_notification_as_read,
    mark_all_as_read
)

notification_bp = Blueprint(
    "notification",
    __name__,
    url_prefix="/notifications"
)


@notification_bp.route("/")
@login_required
def index():
    notifications = get_user_notifications(
        current_user.user_id,
        limit=100
    )

    unread_count = get_unread_count(current_user.user_id)

    return render_template(
        "notifications/index.html",
        notifications=notifications,
        unread_count=unread_count
    )


@notification_bp.route("/read/<int:notification_id>", methods=["POST"])
@login_required
def mark_read(notification_id):
    success = mark_notification_as_read(
        notification_id,
        current_user.user_id
    )

    if not success:
        flash("Notification not found.", "warning")
        return redirect(url_for("notification.index"))

    flash("Notification marked as read.", "success")

    return redirect(url_for("notification.index"))


@notification_bp.route("/read-all", methods=["POST"])
@login_required
def read_all():
    mark_all_as_read(current_user.user_id)

    flash("All notifications marked as read.", "success")

    return redirect(url_for("notification.index"))
