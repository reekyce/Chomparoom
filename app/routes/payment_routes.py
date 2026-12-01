
from datetime import date
from decimal import Decimal, InvalidOperation, ROUND_HALF_UP

from flask import (
    Blueprint,
    render_template,
    request,
    redirect,
    url_for,
    flash,
    abort
)
from flask_login import login_required, current_user
from sqlalchemy import select

from app.extensions import db
from app.models.payment import Payment, PaymentTransaction
from app.models.booking import Booking
from app.models.utility_rate import UtilityRate

from app.services.invoice_service import generate_invoice_number

from app.services.payment_service import (
    prepare_payment_transaction,
    get_suggested_payment_amount,
    confirm_payment,
    reverse_payment
)


payment_bp = Blueprint(
    "payments",
    __name__,
    url_prefix="/payments"
)


# ==================================================
# ACCESS CONTROL
# ==================================================

def get_accessible_payment(payment_id):
    """
    Admin can access all invoices.

    Operators can access invoices belonging to
    bookings they own.
    """

    query = Payment.query.join(
        Booking,
        Payment.booking_id == Booking.booking_id
    ).filter(
        Payment.payment_id == payment_id
    )

    if not current_user.is_admin():
        query = query.filter(
            Booking.created_by == current_user.user_id
        )

    payment = query.first()

    if payment is None:
        abort(404)

    return payment


def get_accessible_transaction(transaction_id):
    """
    Admin can access all transactions.

    Operators can access transactions belonging
    to their own invoices.
    """

    query = PaymentTransaction.query.join(
        Payment,
        PaymentTransaction.payment_id == Payment.payment_id
    ).join(
        Booking,
        Payment.booking_id == Booking.booking_id
    ).filter(
        PaymentTransaction.transaction_id == transaction_id
    )

    if not current_user.is_admin():
        query = query.filter(
            Booking.created_by == current_user.user_id
        )

    transaction = query.first()

    if transaction is None:
        abort(404)

    return transaction


def get_accessible_bookings():
    """Return bookings accessible to the current user."""

    query = Booking.query

    if not current_user.is_admin():
        query = query.filter_by(
            created_by=current_user.user_id
        )

    return query.order_by(
        Booking.created_at.desc()
    ).all()


def get_accessible_booking(booking_id):
    """Prevent Operators from creating invoices for another Operator's booking."""

    query = Booking.query.filter_by(
        booking_id=booking_id
    )

    if not current_user.is_admin():
        query = query.filter_by(
            created_by=current_user.user_id
        )

    booking = query.first()

    if booking is None:
        raise ValueError(
            "Booking not found or you do not have access."
        )

    if booking.created_by is None:
        raise ValueError(
            "This booking does not have an assigned Operator."
        )

    return booking


# ==================================================
# HELPER FUNCTIONS
# ==================================================

def get_latest_rate(utility_type):
    return UtilityRate.query.filter_by(
        utility_type=utility_type
    ).filter(
        UtilityRate.effective_from <= date.today()
    ).order_by(
        UtilityRate.effective_from.desc(),
        UtilityRate.rate_id.desc()
    ).first()


def get_decimal(field):
    raw_value = request.form.get(
        field,
        ""
    ).strip()

    try:
        value = Decimal(raw_value)

    except (InvalidOperation, TypeError):
        raise ValueError(
            f"Invalid value: {field}"
        )

    if not value.is_finite() or value < 0:
        raise ValueError(
            f"Invalid value: {field}"
        )

    return value


def get_optional_decimal(field):
    raw_value = request.form.get(
        field,
        ""
    ).strip()

    if not raw_value:
        return None

    try:
        value = Decimal(raw_value)

    except (InvalidOperation, TypeError):
        raise ValueError(
            f"Invalid value: {field}"
        )

    if not value.is_finite() or value <= 0:
        raise ValueError(
            f"Invalid value: {field}"
        )

    return value


def get_optional_date(field):
    value = request.form.get(
        field,
        ""
    ).strip()

    if not value:
        return None

    try:
        return date.fromisoformat(value)

    except ValueError:
        raise ValueError(
            f"Invalid date: {field}"
        )


def get_payment_owner(payment):
    """
    Get the Operator who owns the invoice.

    Invoice ownership is based on Booking.created_by,
    not Payment.created_by.
    """

    booking = payment.booking

    if booking is None or booking.created_by is None:
        raise ValueError(
            "This invoice does not have an assigned Operator."
        )

    return booking.created_by


def validate_payment_method(method):
    allowed_methods = {
        "Cash",
        "Bank Transfer",
        "QR Payment"
    }

    if method not in allowed_methods:
        raise ValueError(
            "Please select a valid payment method."
        )

    return method


def reopen_completed_booking(booking):
    """
    Reopen a completed booking when creating a new invoice.

    The room must be available and must not have another
    active booking.
    """

    if booking.booking_status != "Completed":
        return False

    room = booking.room

    if room is None:
        raise ValueError(
            "Cannot reopen booking because its room was not found."
        )

    other_active_booking = Booking.query.filter(
        Booking.room_id == room.room_id,
        Booking.booking_id != booking.booking_id,
        Booking.booking_status.in_([
            "Pending",
            "Confirmed"
        ])
    ).first()

    if other_active_booking:
        raise ValueError(
            "Cannot reopen this booking. "
            "Another active booking already uses this room."
        )

    if room.status != "Available":
        raise ValueError(
            f"Room {room.room_number} is not available. "
            "The booking cannot be reopened."
        )

    booking.booking_status = "Confirmed"
    room.status = "Occupied"

    return True


# ==================================================
# PAYMENT LIST
# ==================================================

@payment_bp.route("/")
@login_required
def list_payments():

    search = request.args.get(
        "search",
        ""
    ).strip()

    query = Payment.query.join(
        Booking,
        Payment.booking_id == Booking.booking_id
    )

    if not current_user.is_admin():
        query = query.filter(
            Booking.created_by == current_user.user_id
        )

    if search:
        query = query.filter(
            Payment.invoice_number.ilike(
                f"%{search}%"
            )
        )

    payments = query.order_by(
        Payment.created_at.desc(),
        Payment.payment_id.desc()
    ).all()

    return render_template(
        "payments/index.html",
        payments=payments,
        search=search
    )


# ==================================================
# CREATE INVOICE
# ==================================================

@payment_bp.route(
    "/create",
    methods=["GET", "POST"]
)
@login_required
def create_payment():

    bookings = get_accessible_bookings()

    water_record = get_latest_rate("Water")
    electricity_record = get_latest_rate("Electricity")
    garbage_record = get_latest_rate("Garbage")

    if not all([
        water_record,
        electricity_record,
        garbage_record
    ]):
        flash(
            "Please configure Water, Electricity and Garbage rates first.",
            "warning"
        )

        return redirect(
            url_for("utilities.utility_management")
        )

    water_rate = Decimal(
        str(water_record.price_per_unit)
    )

    electricity_rate = Decimal(
        str(electricity_record.price_per_unit)
    )

    garbage_rate = Decimal(
        str(garbage_record.price_per_unit)
    )

    if request.method == "POST":

        try:
            booking_id = int(
                request.form.get(
                    "booking_id",
                    ""
                )
            )

            booking = get_accessible_booking(
                booking_id
            )

            water_previous = get_decimal(
                "water_previous"
            )

            water_current = get_decimal(
                "water_current"
            )

            electricity_previous = get_decimal(
                "electricity_previous"
            )

            electricity_current = get_decimal(
                "electricity_current"
            )

            if water_current < water_previous:
                raise ValueError(
                    "Current water reading cannot be lower than previous reading."
                )

            if electricity_current < electricity_previous:
                raise ValueError(
                    "Current electricity reading cannot be lower than previous reading."
                )

            room_rent = Decimal(
                str(booking.total_amount)
            )

            if not room_rent.is_finite() or room_rent < 0:
                raise ValueError(
                    "Invalid booking amount."
                )

            water_usage = (
                water_current - water_previous
            )

            electricity_usage = (
                electricity_current - electricity_previous
            )

            water_charge = (
                water_usage * water_rate
            ).quantize(
                Decimal("0.01"),
                rounding=ROUND_HALF_UP
            )

            electricity_charge = (
                electricity_usage * electricity_rate
            ).quantize(
                Decimal("0.01"),
                rounding=ROUND_HALF_UP
            )

            garbage_charge = garbage_rate

            total_amount = (
                room_rent
                + water_charge
                + electricity_charge
                + garbage_charge
            ).quantize(
                Decimal("0.01"),
                rounding=ROUND_HALF_UP
            )

            invoice_date = date.today()

            due_date = get_optional_date(
                "due_date"
            )

            period_start = get_optional_date(
                "period_start"
            )

            period_end = get_optional_date(
                "period_end"
            )

            if period_start and period_end:
                if period_end <= period_start:
                    raise ValueError(
                        "Billing end date must be after start date."
                    )

            if due_date and due_date < invoice_date:
                raise ValueError(
                    "Due date cannot be before invoice date."
                )

            booking_reopened = reopen_completed_booking(
                booking
            )

            invoice_number = generate_invoice_number(
                booking.created_by
            )

            payment = Payment(
                invoice_number=invoice_number,
                booking_id=booking.booking_id,

                # Actual user who created the invoice.
                created_by=current_user.user_id,

                invoice_date=invoice_date,
                due_date=due_date,
                period_start=period_start,
                period_end=period_end,

                room_rent=room_rent,

                water_previous=water_previous,
                water_current=water_current,
                water_usage=water_usage,
                water_rate=water_rate,
                water_charge=water_charge,

                electricity_previous=electricity_previous,
                electricity_current=electricity_current,
                electricity_usage=electricity_usage,
                electricity_rate=electricity_rate,
                electricity_charge=electricity_charge,

                garbage_rate=garbage_rate,
                garbage_charge=garbage_charge,

                total_amount=total_amount,
                payment_status="Not Paid",
                is_completed=False,

                notes=request.form.get(
                    "notes",
                    ""
                ).strip()
            )

            db.session.add(payment)
            db.session.commit()

            if booking_reopened:
                flash(
                    f"Invoice {invoice_number} created successfully. "
                    f"Booking {booking.booking_code} has been reopened.",
                    "success"
                )
            else:
                flash(
                    f"Invoice {invoice_number} created successfully.",
                    "success"
                )

            return redirect(
                url_for(
                    "payments.invoice_detail",
                    payment_id=payment.payment_id
                )
            )

        except (
            ValueError,
            InvalidOperation,
            TypeError,
            KeyError
        ) as error:

            db.session.rollback()

            flash(
                str(error),
                "danger"
            )

        except Exception:

            db.session.rollback()

            flash(
                "Unable to create invoice. Please check your data and try again.",
                "danger"
            )

    return render_template(
        "payments/create.html",
        bookings=bookings,
        water_rate=water_rate,
        electricity_rate=electricity_rate,
        garbage_rate=garbage_rate
    )


# ==================================================
# INVOICE DETAIL
# ==================================================

@payment_bp.route("/<int:payment_id>")
@login_required
def invoice_detail(payment_id):

    payment = get_accessible_payment(
        payment_id
    )

    return render_template(
        "payments/detail.html",
        payment=payment
    )


# ==================================================
# RECORD PAYMENT TRANSACTION
# ==================================================

@payment_bp.route(
    "/<int:payment_id>/record",
    methods=["GET", "POST"]
)
@login_required
def record_transaction(payment_id):

    payment = get_accessible_payment(
        payment_id
    )

    if payment.remaining_balance <= 0:
        flash(
            "This invoice has no remaining balance.",
            "info"
        )

        return redirect(
            url_for(
                "payments.invoice_detail",
                payment_id=payment_id
            )
        )

    if request.method == "POST":

        try:
            currency = request.form.get(
                "currency",
                "USD"
            ).strip().upper()

            if currency not in {"USD", "KHR"}:
                raise ValueError(
                    "Invalid payment currency."
                )

            amount = get_decimal("amount")

            exchange_rate = None

            if currency == "KHR":
                exchange_rate = get_optional_decimal(
                    "exchange_rate_khr"
                )

                if exchange_rate is None:
                    raise ValueError(
                        "Please enter the KHR exchange rate."
                    )

            payment_method = validate_payment_method(
                request.form.get(
                    "payment_method",
                    ""
                ).strip()
            )

            transaction = PaymentTransaction(
                payment_id=payment.payment_id,
                amount=amount,
                currency=currency,
                exchange_rate_khr=exchange_rate,
                payment_method=payment_method,
                transaction_reference=request.form.get(
                    "transaction_reference",
                    ""
                ).strip() or None,
                status="Pending",
                notes=request.form.get(
                    "notes",
                    ""
                ).strip() or None
            )

            operator_id = get_payment_owner(payment)

            prepare_payment_transaction(
                transaction=transaction,
                operator_id=operator_id,
                created_by=current_user.user_id
            )

            db.session.add(transaction)
            db.session.commit()

            flash(
                f"Payment {transaction.payment_code} recorded successfully. "
                "It is waiting for confirmation.",
                "success"
            )

            return redirect(
                url_for(
                    "payments.invoice_detail",
                    payment_id=payment.payment_id
                )
            )

        except (
            ValueError,
            InvalidOperation,
            TypeError
        ) as error:

            db.session.rollback()

            flash(
                str(error),
                "danger"
            )

        except Exception:

            db.session.rollback()

            flash(
                "Unable to record payment. Please check your data and try again.",
                "danger"
            )

    suggested_usd = get_suggested_payment_amount(
        payment,
        currency="USD"
    )

    return render_template(
        "payments/record_payment.html",
        payment=payment,
        suggested_usd=suggested_usd
    )


# ==================================================
# CONFIRM PAYMENT TRANSACTION
# ==================================================

@payment_bp.route(
    "/transaction/<int:transaction_id>/confirm",
    methods=["POST"]
)
@login_required
def confirm_transaction(transaction_id):

    transaction = get_accessible_transaction(
        transaction_id
    )

    payment_id = transaction.payment_id

    try:
        confirm_payment(
            transaction=transaction,
            confirmed_by=current_user.user_id
        )

        db.session.commit()

        flash(
            f"Payment {transaction.payment_code} confirmed successfully.",
            "success"
        )

    except ValueError as error:

        db.session.rollback()

        flash(
            str(error),
            "danger"
        )

    except Exception:

        db.session.rollback()

        flash(
            "Unable to confirm payment. Please try again.",
            "danger"
        )

    return redirect(
        url_for(
            "payments.invoice_detail",
            payment_id=payment_id
        )
    )


# ==================================================
# REVERSE PAYMENT TRANSACTION
# ==================================================

@payment_bp.route(
    "/transaction/<int:transaction_id>/reverse",
    methods=["POST"]
)
@login_required
def reverse_transaction(transaction_id):

    transaction = get_accessible_transaction(
        transaction_id
    )

    payment_id = transaction.payment_id

    try:
        reason = request.form.get(
            "reason",
            ""
        ).strip()

        reverse_payment(
            transaction=transaction,
            reason=reason
        )

        db.session.commit()

        flash(
            f"Payment {transaction.payment_code} reversed successfully.",
            "success"
        )

    except ValueError as error:

        db.session.rollback()

        flash(
            str(error),
            "danger"
        )

    except Exception:

        db.session.rollback()

        flash(
            "Unable to reverse payment. Please try again.",
            "danger"
        )

    return redirect(
        url_for(
            "payments.invoice_detail",
            payment_id=payment_id
        )
    )


# ==================================================
# EDIT INVOICE
# ==================================================

@payment_bp.route(
    "/edit/<int:payment_id>",
    methods=["GET", "POST"]
)
@login_required
def edit_payment(payment_id):

    payment = get_accessible_payment(
        payment_id
    )

    if request.method == "POST":

        try:
            due_date = get_optional_date(
                "due_date"
            )

            period_start = get_optional_date(
                "period_start"
            )

            period_end = get_optional_date(
                "period_end"
            )

            if period_start and period_end:
                if period_end <= period_start:
                    raise ValueError(
                        "Period end must be after period start."
                    )

            payment.due_date = due_date
            payment.period_start = period_start
            payment.period_end = period_end

            payment.notes = request.form.get(
                "notes",
                ""
            ).strip()

            db.session.commit()

            flash(
                "Invoice updated successfully.",
                "success"
            )

            return redirect(
                url_for("payments.list_payments")
            )

        except (
            ValueError,
            InvalidOperation,
            TypeError
        ) as error:

            db.session.rollback()

            flash(
                str(error),
                "danger"
            )

        except Exception:

            db.session.rollback()

            flash(
                "Unable to update invoice. Please try again.",
                "danger"
            )

    return render_template(
        "payments/edit.html",
        payment=payment
    )


# ==================================================
# MARK INVOICE AS PAID
# ==================================================

@payment_bp.route(
    "/<int:payment_id>/mark-paid",
    methods=["POST"]
)
@login_required
def mark_paid(payment_id):

    payment = get_accessible_payment(
        payment_id
    )

    if payment.payment_status == "Paid":
        flash(
            "This invoice is already paid.",
            "info"
        )

    else:
        flash(
            "Please record and confirm a payment transaction. "
            "Invoice status is updated automatically.",
            "warning"
        )

    return redirect(
        url_for(
            "payments.invoice_detail",
            payment_id=payment_id
        )
    )


# ==================================================
# INVOICE COMPLETION
# ==================================================

@payment_bp.route(
    "/<int:payment_id>/complete-booking",
    methods=["POST"]
)
@login_required
def complete_booking(payment_id):

    payment = get_accessible_payment(
        payment_id
    )

    if payment.is_completed:
        flash(
            f"Invoice {payment.invoice_number} is already completed.",
            "info"
        )

        return redirect(
            url_for("payments.list_payments")
        )

    if payment.payment_status != "Paid":
        flash(
            "You must fully pay this invoice before completing it.",
            "warning"
        )

        return redirect(
            url_for("payments.list_payments")
        )

    try:
        payment.is_completed = True

        db.session.commit()

        flash(
            f"Invoice {payment.invoice_number} completed successfully.",
            "success"
        )

    except Exception:

        db.session.rollback()

        flash(
            "Unable to complete this invoice. Please try again.",
            "danger"
        )

    return redirect(
        url_for("payments.list_payments")
    )


# ==================================================
# PAYMENT HISTORY
# ==================================================

@payment_bp.route("/history")
@login_required
def payment_history():

    query = Payment.query.join(
        Booking,
        Payment.booking_id == Booking.booking_id
    )

    if not current_user.is_admin():
        query = query.filter(
            Booking.created_by == current_user.user_id
        )

    payments = query.order_by(
        Payment.created_at.desc(),
        Payment.payment_id.desc()
    ).all()

    return render_template(
        "payments/history.html",
        payments=payments
    )
