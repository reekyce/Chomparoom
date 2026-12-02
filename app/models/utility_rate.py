
from datetime import datetime, timezone

from app.extensions import db


def utc_now():
    return datetime.now(timezone.utc)


class UtilityRate(db.Model):
    __tablename__ = "utility_rates"

    rate_id = db.Column(
        db.Integer,
        primary_key=True
    )

    # OPERATOR WHO OWNS THIS RATE
    # Nullable temporarily to preserve old Admin-created records.
    # New rates must always have an Operator owner.
    operator_id = db.Column(
        db.Integer,
        db.ForeignKey("users.user_id"),
        nullable=True,
        index=True
    )

    operator = db.relationship(
        "User",
        foreign_keys=[operator_id],
        backref=db.backref(
            "utility_rates",
            lazy="select"
        )
    )

    # ACTUAL USER WHO CREATED THIS RATE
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

    # UTILITY INFORMATION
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

    # TIMESTAMP
    created_at = db.Column(
        db.DateTime,
        nullable=False,
        default=utc_now
    )

    def __repr__(self):
        return (
            f"<UtilityRate "
            f"{self.utility_type}: "
            f"{self.price_per_unit} "
            f"(Operator {self.operator_id})>"
        )
