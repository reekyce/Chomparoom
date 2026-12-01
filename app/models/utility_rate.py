
from datetime import datetime, timezone

from app.extensions import db


class UtilityRate(db.Model):
    __tablename__ = "utility_rates"

    rate_id = db.Column(
        db.Integer,
        primary_key=True
    )

    # Rate owner (Operator or Admin-created on behalf of an Operator)
    created_by = db.Column(
        db.Integer,
        db.ForeignKey("users.user_id"),
        nullable=False,
        index=True
    )

    creator = db.relationship(
        "User",
        foreign_keys=[created_by]
    )

    utility_type = db.Column(
        db.String(30),
        nullable=False
    )

    unit = db.Column(
        db.String(20),
        nullable=False
    )

    price_per_unit = db.Column(
        db.Numeric(10, 2),
        nullable=False
    )

    effective_from = db.Column(
        db.Date,
        nullable=False
    )

    created_at = db.Column(
        db.DateTime,
        nullable=False,
        default=lambda: datetime.now(timezone.utc)
    )

    def __repr__(self):
        return f"<UtilityRate {self.utility_type}: {self.price_per_unit}>"
