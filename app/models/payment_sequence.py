
from app.extensions import db


class PaymentSequence(db.Model):
    __tablename__ = "payment_sequences"

    __table_args__ = (
        db.UniqueConstraint(
            "operator_id",
            "year",
            name="uq_payment_sequence_operator_year"
        ),
    )

    sequence_id = db.Column(
        db.Integer,
        primary_key=True
    )

    # Operator who owns this payment code sequence.
    operator_id = db.Column(
        db.Integer,
        db.ForeignKey("users.user_id"),
        nullable=False
    )

    # Sequence resets every year for each Operator.
    year = db.Column(
        db.Integer,
        nullable=False
    )

    last_number = db.Column(
        db.Integer,
        nullable=False,
        default=0,
        server_default="0"
    )

    operator = db.relationship(
        "User",
        foreign_keys=[operator_id]
    )

    def __repr__(self):
        return (
            f"<PaymentSequence "
            f"Operator {self.operator_id}, "
            f"{self.year}: {self.last_number}>"
        )
