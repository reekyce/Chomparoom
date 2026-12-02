
from datetime import datetime, timezone

from app.extensions import db


class Checkout(db.Model):
    __tablename__ = "checkouts"

    __table_args__ = (
        db.CheckConstraint(
            "final_water_reading >= 0",
            name="ck_checkout_water_reading_nonnegative"
        ),
        db.CheckConstraint(
            "final_electricity_reading >= 0",
            name="ck_checkout_electricity_reading_nonnegative"
        ),
        db.CheckConstraint(
            "water_usage >= 0",
            name="ck_checkout_water_usage_nonnegative"
        ),
        db.CheckConstraint(
            "electricity_usage >= 0",
            name="ck_checkout_electricity_usage_nonnegative"
        ),
    )

    checkout_id = db.Column(
        db.Integer,
        primary_key=True
    )

    # Only one checkout record per booking.
    booking_id = db.Column(
        db.Integer,
        db.ForeignKey("bookings.booking_id"),
        nullable=False,
        unique=True
    )

    # Final meter readings.
    final_water_reading = db.Column(
        db.Numeric(10, 2),
        nullable=False
    )

    final_electricity_reading = db.Column(
        db.Numeric(10, 2),
        nullable=False
    )

    # Total consumption during the rental period.
    water_usage = db.Column(
        db.Numeric(10, 2),
        nullable=False
    )

    electricity_usage = db.Column(
        db.Numeric(10, 2),
        nullable=False
    )

    notes = db.Column(
        db.Text,
        nullable=True
    )

    # User who processed checkout.
    created_by = db.Column(
        db.Integer,
        db.ForeignKey("users.user_id"),
        nullable=True
    )

    creator = db.relationship(
        "User",
        foreign_keys=[created_by]
    )

    created_at = db.Column(
        db.DateTime,
        nullable=False,
        default=lambda: datetime.now(timezone.utc)
    )

    booking = db.relationship(
        "Booking",
        backref=db.backref(
            "checkout",
            uselist=False
        )
    )

    def __repr__(self):
        return f"<Checkout {self.checkout_id}>"
