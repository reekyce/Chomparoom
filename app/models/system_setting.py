from datetime import datetime, timezone
from decimal import Decimal
from app.extensions import db


class SystemSetting(db.Model):
    __tablename__ = "system_settings"

    setting_id = db.Column(db.Integer, primary_key=True)
    # NULL means a global default; a user_id can scope settings to an operator.
    user_id = db.Column(db.Integer, db.ForeignKey("users.user_id"), nullable=True, unique=True)
    property_name = db.Column(db.String(150), nullable=False, default="Room Rental")
    exchange_rate_khr = db.Column(db.Numeric(12, 2), nullable=False, default=Decimal("4100.00"))
    grace_period_days = db.Column(db.Integer, nullable=False, default=0)
    late_fee_usd = db.Column(db.Numeric(12, 2), nullable=False, default=Decimal("0.00"))
    default_trash_usd = db.Column(db.Numeric(12, 2), nullable=False, default=Decimal("0.00"))
    default_parking_usd = db.Column(db.Numeric(12, 2), nullable=False, default=Decimal("0.00"))
    default_wifi_usd = db.Column(db.Numeric(12, 2), nullable=False, default=Decimal("0.00"))
    updated_by = db.Column(db.Integer, db.ForeignKey("users.user_id"), nullable=True)
    updated_at = db.Column(db.DateTime, nullable=False, default=lambda: datetime.now(timezone.utc), onupdate=lambda: datetime.now(timezone.utc))

    owner = db.relationship("User", foreign_keys=[user_id])
    updater = db.relationship("User", foreign_keys=[updated_by])
