from datetime import datetime, timezone
from decimal import Decimal
from app.extensions import db


class RoomTransfer(db.Model):
    __tablename__ = "room_transfers"

    transfer_id = db.Column(db.Integer, primary_key=True)
    booking_id = db.Column(db.Integer, db.ForeignKey("bookings.booking_id", ondelete="RESTRICT"), nullable=False, index=True)
    from_room_id = db.Column(db.Integer, db.ForeignKey("rooms.room_id", ondelete="RESTRICT"), nullable=False)
    to_room_id = db.Column(db.Integer, db.ForeignKey("rooms.room_id", ondelete="RESTRICT"), nullable=False)
    transfer_date = db.Column(db.Date, nullable=False, index=True)
    closing_water = db.Column(db.Numeric(12, 3), nullable=False, default=Decimal("0.000"))
    closing_electric = db.Column(db.Numeric(12, 3), nullable=False, default=Decimal("0.000"))
    water_charge_usd = db.Column(db.Numeric(12, 2), nullable=False, default=Decimal("0.00"))
    electric_charge_usd = db.Column(db.Numeric(12, 2), nullable=False, default=Decimal("0.00"))
    utility_charge_usd = db.Column(db.Numeric(12, 2), nullable=False, default=Decimal("0.00"))
    apply_prorated_adjustment = db.Column(db.Boolean, nullable=False, default=False)
    remaining_days = db.Column(db.Integer, nullable=False, default=0)
    prorated_days = db.Column(db.Integer, nullable=False, default=0)
    rent_adjustment_usd = db.Column(db.Numeric(12, 2), nullable=False, default=Decimal("0.00"))
    invoice_payment_id = db.Column(db.Integer, db.ForeignKey("payments.payment_id"), nullable=True)
    transferred_by = db.Column(db.Integer, db.ForeignKey("users.user_id"), nullable=False)
    transferred_at = db.Column(db.DateTime, nullable=False, default=lambda: datetime.now(timezone.utc))
    notes = db.Column(db.Text)

    booking = db.relationship("Booking", backref=db.backref("room_transfers", lazy=True))
    from_room = db.relationship("Room", foreign_keys=[from_room_id])
    to_room = db.relationship("Room", foreign_keys=[to_room_id])
    invoice = db.relationship("Payment", foreign_keys=[invoice_payment_id])
    operator = db.relationship("User", foreign_keys=[transferred_by])

opening_water = db.Column(
    db.Numeric(12, 3),
    nullable=False,
    default=Decimal("0.000")
)

opening_electric = db.Column(
    db.Numeric(12, 3),
    nullable=False,
    default=Decimal("0.000")
)

old_booking_id = db.Column(
    db.Integer,
    db.ForeignKey("bookings.booking_id"),
    nullable=True
)

new_booking_id = db.Column(
    db.Integer,
    db.ForeignKey("bookings.booking_id"),
    nullable=True
)

status = db.Column(
    db.String(20),
    nullable=False,
    default="Pending"
)