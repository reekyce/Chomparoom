from datetime import datetime, timezone
from decimal import Decimal
from app.extensions import db


class MeterReading(db.Model):
    __tablename__ = "meter_readings"

    reading_id = db.Column(db.Integer, primary_key=True)
    booking_id = db.Column(db.Integer, db.ForeignKey("bookings.booking_id", ondelete="RESTRICT"), nullable=False, index=True)
    room_id = db.Column(db.Integer, db.ForeignKey("rooms.room_id", ondelete="RESTRICT"), nullable=False, index=True)
    reading_date = db.Column(db.Date, nullable=False, index=True)
    water_reading = db.Column(db.Numeric(12, 3), nullable=False, default=Decimal("0.000"))
    electricity_reading = db.Column(db.Numeric(12, 3), nullable=False, default=Decimal("0.000"))
    reading_type = db.Column(db.String(30), nullable=False, default="Monthly")
    invoice_payment_id = db.Column(db.Integer, db.ForeignKey("payments.payment_id"), nullable=True)
    recorded_by = db.Column(db.Integer, db.ForeignKey("users.user_id"), nullable=False)
    created_at = db.Column(db.DateTime, nullable=False, default=lambda: datetime.now(timezone.utc))

    booking = db.relationship("Booking", backref=db.backref("meter_readings", lazy=True))
    room = db.relationship("Room")
    invoice = db.relationship("Payment")
    recorder = db.relationship("User")
