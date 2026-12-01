
from app.extensions import db


class InvoiceSequence(db.Model):
    __tablename__ = "invoice_sequences"

    __table_args__ = (
        db.UniqueConstraint(
            "operator_id",
            "year",
            name="uq_invoice_sequence_operator_year"
        ),
    )

    sequence_id = db.Column(
        db.Integer,
        primary_key=True
    )

    operator_id = db.Column(
        db.Integer,
        db.ForeignKey("users.user_id"),
        nullable=False,
        index=True
    )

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
            f"<InvoiceSequence "
            f"Operator {self.operator_id}, "
            f"{self.year}: {self.last_number}>"
        )
