
from app.extensions import db


class InvoiceSequence(db.Model):
    __tablename__ = "invoice_sequences"

    sequence_id = db.Column(
        db.Integer,
        primary_key=True
    )

    year = db.Column(
        db.Integer,
        nullable=False,
        unique=True
    )

    last_number = db.Column(
        db.Integer,
        nullable=False,
        default=0,
        server_default="0"
    )

    def __repr__(self):
        return f"<InvoiceSequence {self.year}: {self.last_number}>"
