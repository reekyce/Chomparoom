
from datetime import date
from flask import Blueprint, render_template, request, abort
from flask_login import login_required, current_user
from sqlalchemy import func

from app.extensions import db
from app.models.payment import Payment
from app.models.booking import Booking
from app.models.room import Room
from app.utils.decorators import permission_required


utility_report_bp = Blueprint(
    "utility_report",
    __name__,
    url_prefix="/utility-report"
)


@utility_report_bp.route("/")
@login_required
@permission_required("utility_expense_report")
def index():

    # Get selected month and year
    today = date.today()

    try:
        month = int(request.args.get("month", today.month))
        year = int(request.args.get("year", today.year))

        if month < 1 or month > 12:
            raise ValueError

        if year < 2000 or year > 2100:
            raise ValueError

    except (ValueError, TypeError):
        abort(400, description="Invalid month or year.")

    # Automatically calculate calendar month boundaries
    start_date = date(year, month, 1)

    if month == 12:
        end_date = date(year + 1, 1, 1)
    else:
        end_date = date(year, month + 1, 1)

    # Base invoice query
    query = (
        db.session.query(
            Booking.created_by.label("operator_id"),
            Room.room_id,
            Room.room_number,

            func.coalesce(
                func.sum(Payment.water_usage), 0
            ).label("water_usage"),

            func.coalesce(
                func.sum(Payment.electricity_usage), 0
            ).label("electricity_usage"),

            func.coalesce(
                func.sum(Payment.water_charge), 0
            ).label("water_charge"),

            func.coalesce(
                func.sum(Payment.electricity_charge), 0
            ).label("electricity_charge"),

        )
        .join(Booking, Payment.booking_id == Booking.booking_id)
        .join(Room, Booking.room_id == Room.room_id)
        .filter(
            Payment.invoice_status == "Issued",
            Payment.invoice_date >= start_date,
            Payment.invoice_date < end_date,
            Booking.created_by.isnot(None)
        )
    )

    # Operators can only see their own records
    is_admin = current_user.is_admin()

    if not is_admin:
        query = query.filter(
            Booking.created_by == current_user.user_id
        )

    # Admin can filter by a specific Operator
    selected_operator_id = None

    if is_admin:
        operator_id = request.args.get("operator_id")

        if operator_id:
            try:
                selected_operator_id = int(operator_id)
            except (ValueError, TypeError):
                abort(400, description="Invalid Operator ID.")

            query = query.filter(
                Booking.created_by == selected_operator_id
            )

    # Group invoice amounts by Operator and Room
    room_rows = (
        query
        .group_by(
            Booking.created_by,
            Room.room_id,
            Room.room_number
        )
        .order_by(
            Booking.created_by,
            Room.room_number
        )
        .all()
    )

    # Build Operator comparison data
    operator_summary = {}

    for row in room_rows:
        operator_id = row.operator_id

        if operator_id not in operator_summary:
            operator_summary[operator_id] = {
                "operator_id": operator_id,
                "water_usage": 0,
                "electricity_usage": 0,
                "water_charge": 0,
                "electricity_charge": 0,
                "total_utility_charge": 0,
            }

        summary = operator_summary[operator_id]

        summary["water_usage"] += row.water_usage
        summary["electricity_usage"] += row.electricity_usage
        summary["water_charge"] += row.water_charge
        summary["electricity_charge"] += row.electricity_charge

        summary["total_utility_charge"] += (
            row.water_charge + row.electricity_charge
        )

    # Overall report summary
    total_water_usage = sum(
        (row.water_usage for row in room_rows), 0
    )

    total_electricity_usage = sum(
        (row.electricity_usage for row in room_rows), 0
    )

    total_water_charge = sum(
        (row.water_charge for row in room_rows), 0
    )

    total_electricity_charge = sum(
        (row.electricity_charge for row in room_rows), 0
    )

    total_utility_charge = (
        total_water_charge + total_electricity_charge
    )

    return render_template(
        "reports/utility_expense_report.html",

        month=month,
        year=year,
        start_date=start_date,
        end_date=end_date,

        is_admin=is_admin,
        selected_operator_id=selected_operator_id,

        room_rows=room_rows,
        operator_summary=list(operator_summary.values()),

        total_water_usage=total_water_usage,
        total_electricity_usage=total_electricity_usage,

        total_water_charge=total_water_charge,
        total_electricity_charge=total_electricity_charge,
        total_utility_charge=total_utility_charge,
    )
