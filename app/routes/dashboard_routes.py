
from datetime import date, datetime, time
from types import SimpleNamespace

from flask import Blueprint, render_template, request, abort
from flask_login import login_required, current_user

from sqlalchemy import func

from app.extensions import db
from app.models import (
    User,
    Room,
    Tenant,
    Booking,
    Payment,
    PaymentTransaction
)


dashboard_bp = Blueprint(
    "dashboard",
    __name__,
    url_prefix="/dashboard"
)


# ================================================
# PAYMENT QUERY
# ================================================

def get_payment_query(operator_id=None):
    """
    Return invoices belonging to the selected operator.

    Ownership is checked through both the invoice creator
    and the linked booking creator.
    """

    query = (
        Payment.query
        .join(
            Booking,
            Payment.booking_id == Booking.booking_id
        )
    )

    if operator_id is not None:
        query = query.filter(
            Payment.created_by == operator_id,
            Booking.created_by == operator_id
        )

    return query


# ================================================
# PREPARE BOOKING DATA
# ================================================

def prepare_booking(booking):
    """Prepare booking information for dashboard templates."""

    return SimpleNamespace(
        booking_id=booking.booking_id,
        booking_code=booking.booking_code,

        customer_name=(
            booking.tenant.full_name
            if booking.tenant else "Unknown"
        ),

        room_number=(
            booking.room.room_number
            if booking.room else "Unknown"
        ),

        check_in=booking.start_date,
        check_out=booking.move_out_date,

        move_in_date=booking.move_in_date,
        move_out_date=booking.move_out_date,

        status=booking.booking_status
    )


# ================================================
# PREPARE PAYMENT DATA
# ================================================

def prepare_payment(payment):
    """Prepare invoice information for dashboard templates."""

    booking = payment.booking
    tenant = booking.tenant if booking else None

    return SimpleNamespace(
        payment_id=payment.payment_id,
        invoice_number=payment.invoice_number,

        customer_name=(
            tenant.full_name if tenant else "Unknown"
        ),

        amount=payment.total_amount or 0,
        amount_paid=payment.amount_paid,
        remaining_balance=payment.remaining_balance,

        payment_date=(
            payment.payment_date or payment.invoice_date
        ),

        status=payment.payment_status
    )


# ================================================
# DASHBOARD
# ================================================

@dashboard_bp.route("/")
@login_required
def index():

    today = date.today()

    # ============================================
    # ADMIN DASHBOARD
    # ============================================

    if current_user.is_admin():

        operators = (
            User.query
            .filter(
                User.role == "Operator",
                User.is_active.is_(True)
            )
            .order_by(User.username.asc())
            .all()
        )

        selected_operator = request.args.get(
            "operator_id",
            "all"
        )

        operator_id = None

        if selected_operator != "all":

            try:
                operator_id = int(selected_operator)

            except (ValueError, TypeError):
                abort(
                    400,
                    description="Invalid operator ID."
                )

            selected_user = User.query.filter_by(
                user_id=operator_id,
                role="Operator"
            ).first()

            if selected_user is None:
                abort(
                    404,
                    description="Operator not found."
                )

        # ----------------------------------------
        # ADMIN QUERIES
        # ----------------------------------------

        room_query = Room.query
        booking_query = Booking.query
        payment_query = get_payment_query()

        if operator_id is not None:

            room_query = room_query.filter(
                Room.created_by == operator_id
            )

            booking_query = booking_query.filter(
                Booking.created_by == operator_id
            )

            payment_query = get_payment_query(
                operator_id
            )

        # ----------------------------------------
        # ROOM STATISTICS
        # ----------------------------------------

        total_rooms = room_query.count()

        available_rooms = room_query.filter(
            Room.status == "Available"
        ).count()

        occupied_rooms = room_query.filter(
            Room.status == "Occupied"
        ).count()

        # ----------------------------------------
        # MONTHLY REVENUE
        # ----------------------------------------

        month_start = today.replace(day=1)

        if month_start.month == 12:

            next_month = date(
                month_start.year + 1,
                1,
                1
            )

        else:

            next_month = date(
                month_start.year,
                month_start.month + 1,
                1
            )

        start_datetime = datetime.combine(
            month_start,
            time.min
        )

        end_datetime = datetime.combine(
            next_month,
            time.min
        )

        revenue_query = (
            db.session.query(
                func.coalesce(
                    func.sum(PaymentTransaction.amount),
                    0
                )
            )
            .join(
                Payment,
                PaymentTransaction.payment_id
                == Payment.payment_id
            )
            .join(
                Booking,
                Payment.booking_id
                == Booking.booking_id
            )
            .filter(
                PaymentTransaction.status == "Confirmed",

                func.coalesce(
                    PaymentTransaction.confirmed_at,
                    PaymentTransaction.received_at
                ) >= start_datetime,

                func.coalesce(
                    PaymentTransaction.confirmed_at,
                    PaymentTransaction.received_at
                ) < end_datetime
            )
        )

        if operator_id is not None:

            revenue_query = revenue_query.filter(
                Payment.created_by == operator_id,
                Booking.created_by == operator_id
            )

        monthly_revenue = (
            revenue_query.scalar() or 0
        )

        # ----------------------------------------
        # RECENT BOOKINGS
        # ----------------------------------------

        recent_booking_records = (
            booking_query
            .order_by(
                Booking.created_at.desc()
            )
            .limit(5)
            .all()
        )

        recent_bookings = [
            prepare_booking(booking)
            for booking in recent_booking_records
        ]

        # ----------------------------------------
        # RECENT PAYMENTS
        # ----------------------------------------

        recent_payment_records = (
            payment_query
            .order_by(
                Payment.created_at.desc()
            )
            .limit(5)
            .all()
        )

        recent_payments = [
            prepare_payment(payment)
            for payment in recent_payment_records
        ]

        # ----------------------------------------
        # ADMIN STATISTICS
        # ----------------------------------------

        stats = {
            "total_rooms": total_rooms,
            "available_rooms": available_rooms,
            "occupied_rooms": occupied_rooms,
            "monthly_revenue": monthly_revenue
        }

        return render_template(
            "dashboard/index.html",

            stats=stats,

            operators=operators,
            selected_operator=selected_operator,

            recent_bookings=recent_bookings,
            recent_payments=recent_payments
        )

    # ============================================
    # OPERATOR DASHBOARD
    # ============================================

    elif current_user.is_operator():

        operator_id = current_user.user_id

        # ----------------------------------------
        # OPERATOR OWNERSHIP FILTERS
        # ----------------------------------------

        room_query = Room.query.filter_by(
            created_by=operator_id
        )

        booking_query = Booking.query.filter_by(
            created_by=operator_id
        )

        payment_query = get_payment_query(
            operator_id
        )

        # ----------------------------------------
        # OPERATOR STATISTICS
        # ----------------------------------------

        total_rooms = room_query.count()

        available_rooms = room_query.filter(
            Room.status == "Available"
        ).count()

        occupied_rooms = room_query.filter(
            Room.status == "Occupied"
        ).count()

        pending_bookings = booking_query.filter(
            Booking.booking_status == "Pending"
        ).count()

        unpaid_payments = payment_query.filter(
            Payment.payment_status != "Paid"
        ).count()

        stats = {
            "total_rooms": total_rooms,
            "available_rooms": available_rooms,
            "occupied_rooms": occupied_rooms,
            "pending_bookings": pending_bookings,
            "unpaid_payments": unpaid_payments
        }

        # ----------------------------------------
        # TODAY'S CHECK-INS
        # ----------------------------------------

        today_checkin_records = (
            booking_query
            .filter(
                Booking.move_in_date == today
            )
            .order_by(
                Booking.created_at.desc()
            )
            .all()
        )

        today_checkins = [
            prepare_booking(booking)
            for booking in today_checkin_records
        ]

        # ----------------------------------------
        # TODAY'S CHECK-OUTS
        # ----------------------------------------

        today_checkout_records = (
            booking_query
            .filter(
                Booking.move_out_date == today
            )
            .order_by(
                Booking.created_at.desc()
            )
            .all()
        )

        today_checkouts = [
            prepare_booking(booking)
            for booking in today_checkout_records
        ]

        # ----------------------------------------
        # RECENT BOOKINGS
        # ----------------------------------------

        recent_booking_records = (
            booking_query
            .order_by(
                Booking.created_at.desc()
            )
            .limit(5)
            .all()
        )

        recent_bookings = [
            prepare_booking(booking)
            for booking in recent_booking_records
        ]

        # ----------------------------------------
        # RECENT PAYMENTS
        # ----------------------------------------

        recent_payment_records = (
            payment_query
            .order_by(
                Payment.created_at.desc()
            )
            .limit(5)
            .all()
        )

        recent_payments = [
            prepare_payment(payment)
            for payment in recent_payment_records
        ]

        # ----------------------------------------
        # RENDER OPERATOR DASHBOARD
        # ----------------------------------------

        return render_template(
            "dashboard/operator.html",

            stats=stats,

            today_checkins=today_checkins,
            today_checkouts=today_checkouts,

            recent_bookings=recent_bookings,
            recent_payments=recent_payments
        )

    # ============================================
    # UNAUTHORIZED
    # ============================================

    return "Unauthorized", 403
