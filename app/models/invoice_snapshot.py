
from datetime import datetime, timezone

from app.extensions import db


def utc_now():
    return datetime.now(timezone.utc)


class InvoiceSnapshot(db.Model):
    __tablename__ = "invoice_snapshots"

    snapshot_id = db.Column(
        db.Integer,
        primary_key=True
    )

    # ONE SNAPSHOT PER INVOICE
    payment_id = db.Column(
        db.Integer,
        db.ForeignKey("payments.payment_id"),
        nullable=False,
        unique=True,
        index=True
    )

    # OPERATOR WHO OWNS THE INVOICE
    operator_id = db.Column(
        db.Integer,
        db.ForeignKey("users.user_id"),
        nullable=False,
        index=True
    )

    # ORIGINAL TEMPLATE REFERENCE
    template_id = db.Column(
        db.Integer,
        db.ForeignKey(
            "invoice_templates.template_id",
            ondelete="SET NULL"
        ),
        nullable=True
    )

    # ORIGINAL INVOICE DATA
    invoice_data = db.Column(
        db.JSON,
        nullable=False
    )

    # ORIGINAL TEMPLATE AND BUSINESS DESIGN
    template_data = db.Column(
        db.JSON,
        nullable=False
    )

    # ISSUE DATE
    issued_at = db.Column(
        db.DateTime,
        nullable=False,
        default=utc_now,
        index=True
    )

    # RELATIONSHIPS
    payment = db.relationship(
        "Payment",
        back_populates="invoice_snapshot"
    )

    operator = db.relationship(
        "User",
        foreign_keys=[operator_id],
        backref=db.backref(
            "invoice_snapshots",
            lazy="select"
        )
    )

    template = db.relationship(
        "InvoiceTemplate",
        backref=db.backref(
            "snapshots",
            lazy="select"
        )
    )

    def __repr__(self):
        return (
            f"<InvoiceSnapshot "
            f"Payment {self.payment_id}>"
        )
