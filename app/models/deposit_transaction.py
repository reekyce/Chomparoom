from datetime import datetime, timezone
from decimal import Decimal
from app.extensions import db


class DepositTransaction(db.Model):
    __tablename__ = "deposit_transactions"

    deposit_transaction_id = db.Column(db.Integer, primary_key=True)
    booking_id = db.Column(db.Integer, db.ForeignKey("bookings.booking_id", ondelete="RESTRICT"), nullable=False, index=True)
    transaction_type = db.Column(db.String(30), nullable=False)  # Received, Deducted, Refunded, Transferred
    amount_usd = db.Column(db.Numeric(12, 2), nullable=False)
    transaction_date = db.Column(db.Date, nullable=False)
    reason = db.Column(db.String(255))
    recorded_by = db.Column(db.Integer, db.ForeignKey("users.user_id"), nullable=False)
    created_at = db.Column(db.DateTime, nullable=False, default=lambda: datetime.now(timezone.utc))

    booking = db.relationship("Booking", backref=db.backref("deposit_transactions", lazy=True))
    recorder = db.relationship("User")
