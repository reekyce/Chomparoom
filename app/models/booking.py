
from datetime import datetime, timezone

from app.extensions import db


class Booking(db.Model):
    __tablename__ = "bookings"

    __table_args__ = (
        db.UniqueConstraint(
            "created_by",
            "booking_code",
            name="uq_booking_operator_code"
        ),
    )

    booking_id = db.Column(
        db.Integer,
        primary_key=True
    )

    # Unique within each operator.
    booking_code = db.Column(
        db.String(30),
        nullable=False
    )

    tenant_id = db.Column(
        db.Integer,
        db.ForeignKey("tenants.tenant_id"),
        nullable=False
    )

    room_id = db.Column(
        db.Integer,
        db.ForeignKey("rooms.room_id"),
        nullable=False
    )

    # Date the booking is created.
    start_date = db.Column(
        db.Date,
        nullable=False
    )

    # Check-in date entered during booking.
    move_in_date = db.Column(
        db.Date,
        nullable=False
    )
    
        # Actual date the tenant moves into the room.
    actual_move_in_date = db.Column(
        db.Date,
        nullable=True
    )

    # Whether the tenant has completed the move-in process.
    is_move_in_completed = db.Column(
        db.Boolean,
        nullable=False,
        default=False
    )

    # Actual date the tenant checks out.
    # NULL means the tenant has not checked out.
    move_out_date = db.Column(
        db.Date,
        nullable=True
    )

    monthly_rent = db.Column(
        db.Numeric(10, 2),
        nullable=False
    )

    # Rental charges are calculated separately.
    total_amount = db.Column(
        db.Numeric(10, 2),
        nullable=False,
        default=0.00
    )

    # Deposit and recurring monthly extras (USD).
    deposit_amount = db.Column(
        db.Numeric(12, 2),
        nullable=False,
        default=0
    )

    deposit_status = db.Column(
        db.String(20),
        nullable=False,
        default="Held"
    )

    trash_fee = db.Column(
        db.Numeric(12, 2),
        nullable=False,
        default=0
    )

    parking_fee = db.Column(
        db.Numeric(12, 2),
        nullable=False,
        default=0
    )

    wifi_fee = db.Column(
        db.Numeric(12, 2),
        nullable=False,
        default=0
    )

    is_active = db.Column(
        db.Boolean,
        nullable=False,
        default=True,
        index=True
    )

    # New bookings are confirmed when saved.
    booking_status = db.Column(
        db.String(20),
        nullable=False,
        default="Confirmed"
    )

    notes = db.Column(
        db.Text,
        nullable=True
    )

    # User who created this booking.
    created_by = db.Column(
        db.Integer,
        db.ForeignKey("users.user_id"),
        nullable=True
    )

    creator = db.relationship(
        "User",
        foreign_keys=[created_by]
    )

    # Meter readings when the tenant checks in.
    move_in_water_reading = db.Column(
        db.Numeric(10, 2),
        nullable=True
    )

    move_in_electricity_reading = db.Column(
        db.Numeric(10, 2),
        nullable=True
    )

    created_at = db.Column(
        db.DateTime,
        nullable=False,
        default=lambda: datetime.now(timezone.utc)
    )

    updated_at = db.Column(
        db.DateTime,
        nullable=False,
        default=lambda: datetime.now(timezone.utc),
        onupdate=lambda: datetime.now(timezone.utc)
    )

    tenant = db.relationship(
        "Tenant",
        backref=db.backref("bookings", lazy=True)
    )

    room = db.relationship(
        "Room",
        backref=db.backref("bookings", lazy=True)
    )

    def __repr__(self):
        return f"<Booking {self.booking_code}>"
