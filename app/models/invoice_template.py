
from datetime import datetime, timezone

from app.extensions import db


def utc_now():
    return datetime.now(timezone.utc)


class InvoiceTemplate(db.Model):
    __tablename__ = "invoice_templates"

    __table_args__ = (
        db.UniqueConstraint(
            "operator_id",
            "template_name",
            name="uq_invoice_template_operator_name"
        ),
    )

    # PRIMARY KEY
    template_id = db.Column(
        db.Integer,
        primary_key=True
    )

    # OPERATOR OWNER
    operator_id = db.Column(
        db.Integer,
        db.ForeignKey("users.user_id"),
        nullable=False,
        index=True
    )

    operator = db.relationship(
        "User",
        foreign_keys=[operator_id],
        backref=db.backref(
            "invoice_templates",
            lazy="select"
        )
    )

    # TEMPLATE INFORMATION
    template_name = db.Column(
        db.String(100),
        nullable=False
    )

    # BUILT-IN DESIGN IDENTIFIER
    # modern, classic, minimal, premium
    design_key = db.Column(
        db.String(30),
        nullable=False,
        default="modern",
        server_default="modern"
    )

    # BUSINESS INFORMATION
    business_name = db.Column(
        db.String(150),
        nullable=True
    )

    business_address = db.Column(
        db.Text,
        nullable=True
    )

    business_phone = db.Column(
        db.String(30),
        nullable=True
    )

    business_email = db.Column(
        db.String(120),
        nullable=True
    )

    logo_path = db.Column(
        db.String(255),
        nullable=True
    )

    # DESIGN SETTINGS
    primary_color = db.Column(
        db.String(20),
        nullable=False,
        default="#800000",
        server_default="#800000"
    )

    language = db.Column(
        db.String(10),
        nullable=False,
        default="en",
        server_default="en"
    )

    # CUSTOMIZATION SETTINGS
    # Stores fonts, colors, labels, visible fields,
    # footer text and other design options.
    customization_data = db.Column(
        db.JSON,
        nullable=False,
        default=dict
    )

    # DEFAULT TEMPLATE
    is_default = db.Column(
        db.Boolean,
        nullable=False,
        default=False,
        server_default=db.false(),
        index=True
    )

    # TIMESTAMPS
    created_at = db.Column(
        db.DateTime,
        nullable=False,
        default=utc_now
    )

    updated_at = db.Column(
        db.DateTime,
        nullable=False,
        default=utc_now,
        onupdate=utc_now
    )

    def __repr__(self):
        return (
            f"<InvoiceTemplate "
            f"{self.template_name} "
            f"(Operator {self.operator_id})>"
        )
