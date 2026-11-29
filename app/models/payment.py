
from datetime import datetime, date, timezone
from decimal import Decimal

from app.extensions import db


def utc_now():
    return datetime.now(timezone.utc)


# =====================================================
# PAYMENT MODEL (INVOICE)
# =====================================================

class Payment(db.Model):
    __tablename__ = "payments"

    __table_args__ = (
        db.UniqueConstraint(
            "created_by",
            "invoice_number",
            name="uq_payment_operator_invoice"
        ),
    )

    payment_id = db.Column(
        db.Integer,
        primary_key=True
    )

    # Invoice number is unique within each operator.
    invoice_number = db.Column(
        db.String(30),
        nullable=False
    )

    booking_id = db.Column(
        db.Integer,
        db.ForeignKey("bookings.booking_id"),
        nullable=False
    )

    invoice_date = db.Column(
        db.Date,
        nullable=False,
        default=date.today
    )

    due_date = db.Column(db.Date, nullable=True)
    period_start = db.Column(db.Date, nullable=True)
    period_end = db.Column(db.Date, nullable=True)

    # =================================================
    # ROOM RENT
    # =================================================

    room_rent = db.Column(
        db.Numeric(10, 2),
        nullable=False,
        default=Decimal("0.00")
    )

    # =================================================
    # WATER METER
    # =================================================

    water_previous = db.Column(
        db.Numeric(10, 3),
        nullable=False,
        default=Decimal("0.000")
    )

    water_current = db.Column(
        db.Numeric(10, 3),
        nullable=False,
        default=Decimal("0.000")
    )

    water_usage = db.Column(
        db.Numeric(10, 3),
        nullable=False,
        default=Decimal("0.000")
    )

    water_rate = db.Column(
        db.Numeric(10, 2),
        nullable=False,
        default=Decimal("0.00")
    )

    water_charge = db.Column(
        db.Numeric(10, 2),
        nullable=False,
        default=Decimal("0.00")
    )

    # =================================================
    # ELECTRICITY METER
    # =================================================

    electricity_previous = db.Column(
        db.Numeric(10, 2),
        nullable=False,
        default=Decimal("0.00")
    )

    electricity_current = db.Column(
        db.Numeric(10, 2),
        nullable=False,
        default=Decimal("0.00")
    )

    electricity_usage = db.Column(
        db.Numeric(10, 2),
        nullable=False,
        default=Decimal("0.00")
    )

    electricity_rate = db.Column(
        db.Numeric(10, 2),
        nullable=False,
        default=Decimal("0.00")
    )

    electricity_charge = db.Column(
        db.Numeric(10, 2),
        nullable=False,
        default=Decimal("0.00")
    )

    # =================================================
    # GARBAGE CHARGE
    # =================================================

    garbage_rate = db.Column(
        db.Numeric(10, 2),
        nullable=False,
        default=Decimal("0.00")
    )

    garbage_charge = db.Column(
        db.Numeric(10, 2),
        nullable=False,
        default=Decimal("0.00")
    )

    # =================================================
    # INVOICE TOTAL
    # =================================================

    total_amount = db.Column(
        db.Numeric(10, 2),
        nullable=False,
        default=Decimal("0.00")
    )

    # =================================================
    # PAYMENT SUMMARY
    # =================================================

    payment_method = db.Column(
        db.String(30),
        nullable=True
    )

    payment_status = db.Column(
        db.String(20),
        nullable=False,
        default="Not Paid",
        index=True
    )

    payment_date = db.Column(
        db.DateTime,
        nullable=True
    )

    notes = db.Column(
        db.Text,
        nullable=True
    )

    # =================================================
    # INDIVIDUAL INVOICE COMPLETION
    # =================================================

    is_completed = db.Column(
        db.Boolean,
        nullable=False,
        default=False,
        server_default=db.false(),
        index=True
    )

    # =================================================
    # CREATOR
    # =================================================

    created_by = db.Column(
        db.Integer,
        db.ForeignKey("users.user_id"),
        nullable=True
    )

    creator = db.relationship(
        "User",
        foreign_keys=[created_by]
    )

    # =================================================
    # TIMESTAMPS
    # =================================================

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

    # =================================================
    # BOOKING RELATIONSHIP
    # =================================================

    booking = db.relationship(
        "Booking",
        backref=db.backref("payments", lazy=True)
    )

    # =================================================
    # PAYMENT TRANSACTIONS
    # =================================================

    transactions = db.relationship(
        "PaymentTransaction",
        back_populates="invoice",
        lazy="select",
        cascade="save-update, merge"
    )

    # =================================================
    # CALCULATED PAYMENT INFORMATION
    # =================================================

    @property
    def amount_paid(self):
        return sum(
            (
                transaction.amount
                for transaction in self.transactions
                if transaction.status == "Confirmed"
            ),
            Decimal("0.00")
        )

    @property
    def remaining_balance(self):
        balance = (
            Decimal(str(self.total_amount or 0))
            - self.amount_paid
        )

        return max(balance, Decimal("0.00"))

    def __repr__(self):
        return f"<Payment {self.invoice_number}>"


# =====================================================
# PAYMENT TRANSACTION MODEL
# =====================================================

class PaymentTransaction(db.Model):
    __tablename__ = "payment_transactions"

    transaction_id = db.Column(
        db.Integer,
        primary_key=True
    )

    payment_id = db.Column(
        db.Integer,
        db.ForeignKey(
            "payments.payment_id",
            ondelete="RESTRICT"
        ),
        nullable=False,
        index=True
    )

    # =================================================
    # TRANSACTION AMOUNT
    # =================================================

    amount = db.Column(
        db.Numeric(10, 2),
        nullable=False
    )

    currency = db.Column(
        db.String(3),
        nullable=False,
        default="USD"
    )

    exchange_rate_khr = db.Column(
        db.Numeric(12, 2),
        nullable=True
    )

    amount_usd = db.Column(
        db.Numeric(12, 2),
        nullable=True
    )

    # =================================================
    # PAYMENT METHOD
    # =================================================

    payment_method = db.Column(
        db.String(30),
        nullable=False
    )

    transaction_reference = db.Column(
        db.String(100),
        nullable=True,
        index=True
    )

    # =================================================
    # TRANSACTION STATUS
    # =================================================

    status = db.Column(
        db.String(20),
        nullable=False,
        default="Pending",
        index=True
    )

    notes = db.Column(
        db.Text,
        nullable=True
    )

    # =================================================
    # CREATED BY
    # =================================================

    created_by = db.Column(
        db.Integer,
        db.ForeignKey("users.user_id"),
        nullable=True
    )

    creator = db.relationship(
        "User",
        foreign_keys=[created_by]
    )

    # =================================================
    # CONFIRMED BY
    # =================================================

    confirmed_by = db.Column(
        db.Integer,
        db.ForeignKey("users.user_id"),
        nullable=True
    )

    confirmer = db.relationship(
        "User",
        foreign_keys=[confirmed_by]
    )

    confirmed_at = db.Column(
        db.DateTime,
        nullable=True
    )

    # =================================================
    # TIMESTAMPS
    # =================================================

    received_at = db.Column(
        db.DateTime,
        nullable=False,
        default=utc_now
    )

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

    # =================================================
    # INVOICE RELATIONSHIP
    # =================================================

    invoice = db.relationship(
        "Payment",
        back_populates="transactions"
    )

    def __repr__(self):
        return (
            f"<PaymentTransaction "
            f"{self.transaction_id}: {self.amount}>"
        )
