
from datetime import datetime, timezone
from decimal import Decimal

from app.extensions import db


class Utility(db.Model):
    __tablename__ = "utilities"

    utility_id = db.Column(
        db.Integer,
        primary_key=True
    )

    utility_name = db.Column(
        db.String(50),
        nullable=False
    )
    # Water, Electricity, Garbage, Internet, etc.

    unit = db.Column(
        db.String(30),
        nullable=False
    )
    # m3, kWh, Month, etc.

    rate = db.Column(
        db.Numeric(12, 2),
        nullable=False,
        default=Decimal("0.00")
    )

    currency = db.Column(
        db.String(3),
        nullable=False,
        default="USD"
    )

    description = db.Column(
        db.Text,
        nullable=True
    )

    is_active = db.Column(
        db.Boolean,
        nullable=False,
        default=True
    )

    created_by = db.Column(
        db.Integer,
        db.ForeignKey("users.user_id"),
        nullable=False,
        index=True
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

    creator = db.relationship(
        "User",
        foreign_keys=[created_by]
    )

    def __repr__(self):
        return f"<Utility {self.utility_name}>"
