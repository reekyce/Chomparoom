from datetime import date, datetime, time, timedelta
from decimal import Decimal
from types import SimpleNamespace

from flask import Blueprint, render_template, request, abort
from flask_login import login_required, current_user

from sqlalchemy import case, extract, func, cast, Date

from app.extensions import db
from app.models import (
    User,
    Room,
    Booking,
    Payment,
    PaymentTransaction
)
from app.models.expense import Expense


dashboard_bp = Blueprint(
    "dashboard",
    __name__,
    url_prefix="/dashboard"
)


# ================================================
# COMMON HELPERS
# ================================================

def money(value):
    return Decimal(str(value or 0))


def get_next_month(month_date):
    if month_date.month == 12:
        return date(month_date.year + 1, 1, 1)

    return date(
        month_date.year,
        month_date.month + 1,
        1
    )


def shift_month(month_date, offset):
    month_index = (
        month_date.year * 12
        + month_date.month - 1
        + offset
    )

    year = month_index // 12
    month = month_index % 12 + 1

    return date(year, month, 1)


def get_operator_date_range():

    today = date.today()

    selected_range = request.args.get(
        "date_range",
        "this_month"
    )

    if selected_range == "today":
        start_date = today
        end_date = today

    elif selected_range == "last_7_days":
        start_date = today - timedelta(days=6)
        end_date = today

    elif selected_range == "last_30_days":
        start_date = today - timedelta(days=29)
        end_date = today

    elif selected_range == "this_month":
        start_date = today.replace(day=1)
        end_date = today

    elif selected_range == "last_month":
        first_day_this_month = today.replace(day=1)
        end_date = first_day_this_month - timedelta(days=1)
        start_date = end_date.replace(day=1)

    elif selected_range == "custom":
        try:
            start_date = date.fromisoformat(
                request.args.get("start_date", "")
            )

            end_date = date.fromisoformat(
                request.args.get("end_date", "")
            )

        except ValueError:
            abort(
                400,
                description="Invalid custom date range."
            )

        if start_date > end_date:
            abort(
                400,
                description="Start date cannot be after end date."
            )

        if (end_date - start_date).days > 365:
            abort(
                400,
                description="Custom date range cannot exceed 366 days."
            )

    else:
        abort(
            400,
            description="Invalid date range."
        )

    return {
        "date_range": selected_range,
        "start_date": start_date,
        "end_date": end_date
    }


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


def get_room_statistics(room_query):

    total = room_query.count()

    available = room_query.filter(
        Room.status == "Available"
    ).count()

    occupied = room_query.filter(
        Room.status == "Occupied"
    ).count()

    maintenance = room_query.filter(
        Room.status == "Maintenance"
    ).count()

    return {
        "total_rooms": total,
        "available_rooms": available,
        "occupied_rooms": occupied,
        "maintenance_rooms": maintenance
    }


# ================================================
# PREPARE BOOKING DATA
# ================================================

def prepare_booking(booking):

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

        due_date=payment.due_date,
        status=payment.payment_status
    )


# ================================================
# PREPARE PAYMENT TRANSACTION
# ================================================

def prepare_transaction(transaction):

    payment = transaction.invoice
    booking = payment.booking if payment else None
    tenant = booking.tenant if booking else None
    room = booking.room if booking else None

    # Use the saved USD equivalent.
    amount_usd = transaction.amount_usd

    # Fallback for older transactions.
    if amount_usd is None:

        if transaction.currency == "USD":
            amount_usd = money(transaction.amount)

        elif (
            transaction.currency == "KHR"
            and transaction.exchange_rate_khr
            and money(transaction.exchange_rate_khr) > 0
        ):
            amount_usd = (
                money(transaction.amount)
                / money(transaction.exchange_rate_khr)
            )

        else:
            amount_usd = Decimal("0.00")

    transaction_date = (
        transaction.confirmed_at
        or transaction.received_at
    )

    return SimpleNamespace(
        transaction_id=transaction.transaction_id,
        payment_code=transaction.payment_code,

        invoice_number=(
            payment.invoice_number if payment else "-"
        ),

        customer_name=(
            tenant.full_name if tenant else "Unknown"
        ),

        room_number=(
            room.room_number if room else "Unknown"
        ),

        amount=transaction.amount,
        amount_usd=amount_usd,
        currency=transaction.currency,

        payment_method=transaction.payment_method,
        transaction_date=transaction_date
    )


# ================================================
# PAYMENT OVERVIEW AND REMINDERS
# ================================================

def get_payment_overview(
    operator_id,
    today,
    start_date=None,
    end_date=None
):

    invoice_query = get_payment_query(operator_id)

    invoice_query = invoice_query.filter(
        Payment.invoice_status == "Issued"
    )

    if start_date is not None:
        invoice_query = invoice_query.filter(
            Payment.invoice_date >= start_date
        )

    if end_date is not None:
        invoice_query = invoice_query.filter(
            Payment.invoice_date <= end_date
        )

    invoices = invoice_query.all()

    paid_count = 0
    partial_count = 0
    unpaid_count = 0
    overdue_count = 0

    outstanding_amount = Decimal("0.00")

    for invoice in invoices:

        remaining = money(invoice.remaining_balance)
        amount_paid = money(invoice.amount_paid)

        if remaining <= 0:
            paid_count += 1

        elif amount_paid > 0:
            partial_count += 1

        else:
            unpaid_count += 1

        if (
            invoice.due_date
            and invoice.due_date < today
            and remaining > 0
        ):
            overdue_count += 1

        outstanding_amount += remaining

    return {
        "paid_count": paid_count,
        "partial_count": partial_count,
        "unpaid_count": unpaid_count,
        "overdue_count": overdue_count,
        "outstanding_amount": outstanding_amount
    }


def get_payment_reminders(operator_id, today):

    reminder_end = today + timedelta(days=7)

    query = get_payment_query(operator_id)

    query = query.filter(
        Payment.invoice_status == "Issued",
        Payment.due_date <= reminder_end
    ).order_by(
        Payment.due_date.asc()
    )

    invoices = query.all()

    reminders = []

    for invoice in invoices:

        remaining = money(invoice.remaining_balance)

        if remaining <= 0:
            continue

        booking = invoice.booking
        tenant = booking.tenant if booking else None
        room = booking.room if booking else None

        days_until_due = (
            invoice.due_date - today
        ).days

        if days_until_due < 0:
            reminder_status = "Overdue"

        elif days_until_due == 0:
            reminder_status = "Due today"

        else:
            reminder_status = "Due soon"

        reminders.append(
            SimpleNamespace(
                payment_id=invoice.payment_id,
                invoice_number=invoice.invoice_number,

                customer_name=(
                    tenant.full_name if tenant else "Unknown"
                ),

                room_number=(
                    room.room_number if room else "Unknown"
                ),

                due_date=invoice.due_date,
                remaining_balance=remaining,

                days_until_due=days_until_due,
                status=reminder_status
            )
        )

    return reminders[:8]


from sqlalchemy import case, extract, func, cast, Date


# ================================================
# OPERATOR FINANCIAL CHART
# ================================================

def get_operator_financial_chart(
    operator_id,
    start_date,
    end_date
):

    start_datetime = datetime.combine(
        start_date,
        time.min
    )

    end_datetime = datetime.combine(
        end_date + timedelta(days=1),
        time.min
    )

    # --------------------------------------------
    # TRANSACTION USD CONVERSION
    # --------------------------------------------

    khr_usd = (
        PaymentTransaction.amount
        / func.nullif(
            PaymentTransaction.exchange_rate_khr,
            0
        )
    )

    fallback_usd = case(
        (
            PaymentTransaction.currency == "USD",
            PaymentTransaction.amount
        ),
        (
            PaymentTransaction.currency == "KHR",
            func.coalesce(khr_usd, 0)
        ),
        else_=0
    )

    transaction_usd = func.coalesce(
        PaymentTransaction.amount_usd,
        fallback_usd
    )

    transaction_date = func.coalesce(
        PaymentTransaction.confirmed_at,
        PaymentTransaction.received_at
    )

    transaction_day = cast(
        transaction_date,
        Date
    )

    # --------------------------------------------
    # REVENUE BY DAY
    # --------------------------------------------

    revenue_rows = (
        db.session.query(
            transaction_day.label("day"),
            func.sum(transaction_usd).label("total")
        )
        .join(
            Payment,
            PaymentTransaction.payment_id
            == Payment.payment_id
        )
        .join(
            Booking,
            Payment.booking_id == Booking.booking_id
        )
        .filter(
            PaymentTransaction.status == "Confirmed",
            Payment.created_by == operator_id,
            Booking.created_by == operator_id,
            transaction_date >= start_datetime,
            transaction_date < end_datetime
        )
        .group_by(
            transaction_day
        )
        .all()
    )

    # --------------------------------------------
    # EXPENSES BY DAY
    # --------------------------------------------

    expense_rows = (
        db.session.query(
            Expense.expense_date.label("day"),
            func.sum(Expense.amount_usd).label("total")
        )
        .filter(
            Expense.created_by == operator_id,
            Expense.expense_date >= start_date,
            Expense.expense_date <= end_date
        )
        .group_by(
            Expense.expense_date
        )
        .all()
    )

    revenue_by_day = {
        row.day: money(row.total)
        for row in revenue_rows
    }

    expense_by_day = {
        row.day: money(row.total)
        for row in expense_rows
    }

    # --------------------------------------------
    # BUILD DAILY CHART
    # --------------------------------------------

    labels = []
    revenue_values = []
    expense_values = []

    current_date = start_date

    total_revenue = Decimal("0.00")
    total_expenses = Decimal("0.00")

    while current_date <= end_date:

        revenue = revenue_by_day.get(
            current_date,
            Decimal("0.00")
        )

        expense = expense_by_day.get(
            current_date,
            Decimal("0.00")
        )

        labels.append(
            current_date.strftime("%d %b")
        )

        revenue_values.append(float(revenue))
        expense_values.append(float(expense))

        total_revenue += revenue
        total_expenses += expense

        current_date += timedelta(days=1)

    chart = {
        "labels": labels,
        "revenue": revenue_values,
        "expenses": expense_values
    }

    return chart, total_revenue, total_expenses



# ================================================
# ADMIN FINANCIAL CHART
# ================================================

def get_financial_chart(operator_id, today):

    current_month = today.replace(day=1)

    first_month = shift_month(current_month, -5)
    next_month = get_next_month(current_month)

    start_datetime = datetime.combine(first_month, time.min)
    end_datetime = datetime.combine(next_month, time.min)

    # --------------------------------------------
    # TRANSACTION USD VALUE
    # --------------------------------------------

    khr_usd = (
        PaymentTransaction.amount
        / func.nullif(
            PaymentTransaction.exchange_rate_khr,
            0
        )
    )

    fallback_usd = case(
        (
            PaymentTransaction.currency == "USD",
            PaymentTransaction.amount
        ),
        (
            PaymentTransaction.currency == "KHR",
            func.coalesce(khr_usd, 0)
        ),
        else_=0
    )

    transaction_usd = func.coalesce(
        PaymentTransaction.amount_usd,
        fallback_usd
    )

    transaction_date = func.coalesce(
        PaymentTransaction.confirmed_at,
        PaymentTransaction.received_at
    )

    year_expression = extract("year", transaction_date)
    month_expression = extract("month", transaction_date)

    # --------------------------------------------
    # REVENUE BY MONTH
    # --------------------------------------------

    revenue_query = (
        db.session.query(
            year_expression.label("year"),
            month_expression.label("month"),
            func.sum(transaction_usd).label("total")
        )
        .join(
            Payment,
            PaymentTransaction.payment_id == Payment.payment_id
        )
        .join(
            Booking,
            Payment.booking_id == Booking.booking_id
        )
        .filter(
            PaymentTransaction.status == "Confirmed",
            transaction_date >= start_datetime,
            transaction_date < end_datetime
        )
    )

    if operator_id is not None:
        revenue_query = revenue_query.filter(
            Payment.created_by == operator_id,
            Booking.created_by == operator_id
        )

    revenue_rows = (
        revenue_query
        .group_by(
            year_expression,
            month_expression
        )
        .all()
    )

    revenue_by_month = {
        (int(row.year), int(row.month)): money(row.total)
        for row in revenue_rows
    }

    # --------------------------------------------
    # EXPENSES BY MONTH
    # --------------------------------------------

    expense_year = extract("year", Expense.expense_date)
    expense_month = extract("month", Expense.expense_date)

    expense_query = (
        db.session.query(
            expense_year.label("year"),
            expense_month.label("month"),
            func.sum(Expense.amount_usd).label("total")
        )
        .filter(
            Expense.expense_date >= first_month,
            Expense.expense_date < next_month
        )
    )

    if operator_id is not None:
        expense_query = expense_query.filter(
            Expense.created_by == operator_id
        )

    expense_rows = (
        expense_query
        .group_by(
            expense_year,
            expense_month
        )
        .all()
    )

    expenses_by_month = {
        (int(row.year), int(row.month)): money(row.total)
        for row in expense_rows
    }

    # --------------------------------------------
    # BUILD SIX-MONTH CHART
    # --------------------------------------------

    labels = []
    revenue_values = []
    expense_values = []

    for offset in range(6):

        month_date = shift_month(first_month, offset)

        key = (month_date.year, month_date.month)

        revenue = revenue_by_month.get(
            key,
            Decimal("0.00")
        )

        expense = expenses_by_month.get(
            key,
            Decimal("0.00")
        )

        labels.append(month_date.strftime("%b %Y"))

        revenue_values.append(float(revenue))
        expense_values.append(float(expense))

    current_key = (current_month.year, current_month.month)

    monthly_revenue = revenue_by_month.get(
        current_key,
        Decimal("0.00")
    )

    monthly_expenses = expenses_by_month.get(
        current_key,
        Decimal("0.00")
    )

    return {
        "labels": labels,
        "revenue": revenue_values,
        "expenses": expense_values
    }, monthly_revenue, monthly_expenses



# ================================================
# RECENT CONFIRMED TRANSACTIONS
# ================================================

def get_recent_transactions(
    operator_id=None,
    start_date=None,
    end_date=None
):

    transaction_date = func.coalesce(
        PaymentTransaction.confirmed_at,
        PaymentTransaction.received_at
    )

    query = (
        PaymentTransaction.query
        .join(
            Payment,
            PaymentTransaction.payment_id
            == Payment.payment_id
        )
        .join(
            Booking,
            Payment.booking_id == Booking.booking_id
        )
        .filter(
            PaymentTransaction.status == "Confirmed"
        )
    )

    if operator_id is not None:
        query = query.filter(
            Payment.created_by == operator_id,
            Booking.created_by == operator_id
        )

    if start_date is not None:
        query = query.filter(
            transaction_date >= datetime.combine(
                start_date,
                time.min
            )
        )

    if end_date is not None:
        query = query.filter(
            transaction_date < datetime.combine(
                end_date + timedelta(days=1),
                time.min
            )
        )

    records = (
        query
        .order_by(transaction_date.desc())
        .limit(5)
        .all()
    )

    return [
        prepare_transaction(transaction)
        for transaction in records
    ]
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
        payment_query = get_payment_query(operator_id)

        if operator_id is not None:

            room_query = room_query.filter(
                Room.created_by == operator_id
            )

            booking_query = booking_query.filter(
                Booking.created_by == operator_id
            )

        # ----------------------------------------
        # ROOM STATISTICS
        # ----------------------------------------

        room_stats = get_room_statistics(
            room_query
        )

        # ----------------------------------------
        # FINANCIAL CHART
        # ----------------------------------------

        financial_chart, monthly_revenue, monthly_expenses = (
            get_financial_chart(
                operator_id,
                today
            )
        )

        # ----------------------------------------
        # PAYMENT OVERVIEW
        # ----------------------------------------

        payment_overview = get_payment_overview(
            operator_id,
            today
        )

        # ----------------------------------------
        # UPCOMING REMINDERS
        # ----------------------------------------

        payment_reminders = get_payment_reminders(
            operator_id,
            today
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
        # RECENT INVOICES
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
        # RECENT CONFIRMED TRANSACTIONS
        # ----------------------------------------

        recent_transactions = get_recent_transactions(
            operator_id
        )

        # ----------------------------------------
        # ADMIN COUNTS
        # ----------------------------------------

        total_operators = User.query.filter_by(
            role="Operator"
        ).count()
        
        stats = {
            # Keep your existing statistics
            "total_operators": total_operators,
        }

        active_operators = User.query.filter(
            User.role == "Operator",
            User.is_active.is_(True)
        ).count()

        # ----------------------------------------
        # ADMIN STATISTICS
        # ----------------------------------------

        stats = {
            **room_stats,

            "monthly_revenue": monthly_revenue,
            "monthly_expenses": monthly_expenses,

            "net_income": (
                monthly_revenue - monthly_expenses
            ),

            "total_operators": total_operators,
            "active_operators": active_operators
        }

        return render_template(
            "dashboard/index.html",

            stats=stats,

            operators=operators,
            selected_operator=selected_operator,

            financial_chart=financial_chart,
            payment_overview=payment_overview,
            payment_reminders=payment_reminders,

            recent_bookings=recent_bookings,
            recent_payments=recent_payments,
            recent_transactions=recent_transactions
        )

    # ============================================
    # OPERATOR DASHBOARD
    # ============================================

    elif current_user.is_operator():

        operator_id = current_user.user_id

        date_filter = get_operator_date_range()

        start_date = date_filter["start_date"]
        end_date = date_filter["end_date"]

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
        # ROOM STATISTICS
        # ----------------------------------------

        room_stats = get_room_statistics(
            room_query
        )

        # ----------------------------------------
        # FINANCIAL CHART
        # ----------------------------------------

        financial_chart, monthly_revenue, monthly_expenses = (
            get_operator_financial_chart(
                operator_id,
                start_date,
                end_date
            )
        )

        # ----------------------------------------
        # PAYMENT OVERVIEW
        # ----------------------------------------

        payment_overview = get_payment_overview(
            operator_id,
            today,
            start_date=start_date,
            end_date=end_date
        )

        # ----------------------------------------
        # PAYMENT REMINDERS
        # ----------------------------------------

        payment_reminders = get_payment_reminders(
            operator_id,
            today
        )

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
            .filter(
                Booking.created_at >= datetime.combine(
                    start_date,
                    time.min
                ),
                Booking.created_at < datetime.combine(
                    end_date + timedelta(days=1),
                    time.min
                )
            )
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
        # RECENT INVOICES
        # ----------------------------------------

        recent_payment_records = (
            payment_query
            .filter(
                Payment.invoice_date >= start_date,
                Payment.invoice_date <= end_date
            )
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
        # RECENT CONFIRMED TRANSACTIONS
        # ----------------------------------------

        recent_transactions = get_recent_transactions(
            operator_id,
            start_date,
            end_date
        )

        # ----------------------------------------
        # OPERATOR STATISTICS
        # ----------------------------------------

        stats = {
            **room_stats,

            "monthly_revenue": monthly_revenue,
            "monthly_expenses": monthly_expenses,

            "net_income": (
                monthly_revenue - monthly_expenses
            ),

            "pending_bookings": booking_query.filter(
                Booking.booking_status == "Pending"
            ).count(),

            "unpaid_payments": (
                payment_query
                .filter(
                    Payment.payment_status != "Paid"
                )
                .count()
            )
        }

        # ----------------------------------------
        # RENDER OPERATOR DASHBOARD
        # ----------------------------------------

        return render_template(
            "dashboard/operator.html",

            stats=stats,

            financial_chart=financial_chart,
            payment_overview=payment_overview,
            payment_reminders=payment_reminders,

            today_checkins=today_checkins,
            today_checkouts=today_checkouts,

            recent_bookings=recent_bookings,
            recent_payments=recent_payments,
            recent_transactions=recent_transactions,

            date_filter=date_filter
        )

    # ============================================
    # UNAUTHORIZED
    # ============================================

    return "Unauthorized", 403
