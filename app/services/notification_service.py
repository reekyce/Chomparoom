
from datetime import datetime, timezone

from sqlalchemy.exc import IntegrityError

from app.extensions import db
from app.models.notification import Notification


def create_notification(
    user_id,
    title,
    message,
    notification_type,
    related_url=None,
    deduplication_key=None
):
    """Create a notification without duplicating automatic reminders."""

    if deduplication_key:
        existing = Notification.query.filter_by(
            deduplication_key=deduplication_key
        ).first()

        if existing:
            return existing

    notification = Notification(
        user_id=user_id,
        title=title,
        message=message,
        notification_type=notification_type,
        related_url=related_url,
        deduplication_key=deduplication_key
    )

    try:
        db.session.add(notification)
        db.session.commit()
        return notification

    except IntegrityError:
        db.session.rollback()

        if deduplication_key:
            return Notification.query.filter_by(
                deduplication_key=deduplication_key
            ).first()

        raise


def get_user_notifications(user_id, limit=20):
    return (
        Notification.query
        .filter_by(user_id=user_id)
        .order_by(Notification.created_at.desc())
        .limit(limit)
        .all()
    )


def get_unread_count(user_id):
    return Notification.query.filter_by(
        user_id=user_id,
        is_read=False
    ).count()


def mark_notification_as_read(notification_id, user_id):
    notification = Notification.query.filter_by(
        notification_id=notification_id,
        user_id=user_id
    ).first()

    if not notification:
        return False

    notification.mark_as_read()
    db.session.commit()

    return True


def mark_all_as_read(user_id):
    notifications = Notification.query.filter_by(
        user_id=user_id,
        is_read=False
    ).all()

    for notification in notifications:
        notification.mark_as_read()

    db.session.commit()

    return len(notifications)
