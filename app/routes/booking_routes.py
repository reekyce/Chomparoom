import csv
import io

from datetime import datetime, date
from decimal import Decimal, ROUND_HALF_UP, InvalidOperation

from flask import (
    Blueprint,
    render_template,
    request,
    redirect,
    url_for,
    flash,
    abort,
    Response
)

from flask_login import login_required, current_user
from sqlalchemy import or_
from sqlalchemy.exc import IntegrityError

from app.extensions import db
from app.models.booking import Booking
from app.models.room import Room
from app.models.tenant import Tenant
from app.models.checkout import Checkout
from app.models.user import User


booking_bp = Blueprint(
    "bookings",
    __name__,
    url_prefix="/bookings"
)


BOOKING_STATUSES = [
    "Pending",
    "Confirmed",
    "Cancelled",
    "Completed"
]


# =========================
# ACCESS CONTROL
# =========================

def get_accessible_booking(booking_id):

    query = Booking.query.filter_by(
        booking_id=booking_id
    )

    if not current_user.is_admin():
        query = query.filter_by(
            created_by=current_user.user_id
        )

    booking = query.first()

    if booking is None:
        abort(404)

    return booking


def get_accessible_room(room_id, lock=False):

    query = Room.query.filter_by(
        room_id=room_id
    )

    if not current_user.is_admin():
        query = query.filter_by(
            created_by=current_user.user_id
        )

    if lock:
        query = query.with_for_update()

    room = query.first()

    if room is None:
        raise ValueError(
            "Room not found or you do not have access."
        )

    return room


# =========================
# HELPER FUNCTIONS
# =========================

def parse_date(value, field_name):

    try:
        return datetime.strptime(
            value,
            "%Y-%m-%d"
        ).date()

    except (ValueError, TypeError):
        raise ValueError(
            f"Please enter a valid {field_name}."
        )


def parse_amount(value, field_name):

    try:

        amount = Decimal(value).quantize(
            Decimal("0.01"),
            rounding=ROUND_HALF_UP
        )

        if not amount.is_finite() or amount < 0:
            raise ValueError

        return amount

    except (InvalidOperation, ValueError, TypeError):
        raise ValueError(
            f"{field_name} must be a valid non-negative amount."
        )


def parse_meter_reading(value, field_name):

    try:

        reading = Decimal(value).quantize(
            Decimal("0.01"),
            rounding=ROUND_HALF_UP
        )

        if not reading.is_finite() or reading < 0:
            raise ValueError

        return reading

    except (InvalidOperation, ValueError, TypeError):
        raise ValueError(
            f"{field_name} must be a valid non-negative number."
        )


def generate_operator_code(model, prefix, user_id, field_name):
    """
    Generate codes starting at 101 for each operator.

    Examples:
        Tenant: T101, T102, T103
        Booking: B101, B102, B103

    Codes are unique within each operator.
    """

    # Lock the operator row to reduce concurrent code collisions.
    user = User.query.filter_by(
        user_id=user_id
    ).with_for_update().first()

    if user is None:
        raise ValueError(
            "Unable to identify the operator creating this record."
        )

    records = model.query.filter_by(
        created_by=user_id
    ).with_entities(
        getattr(model, field_name)
    ).all()

    highest_number = 100

    for record in records:

        code = record[0]

        if not code:
            continue

        code = str(code).strip()

        if code.startswith(prefix):

            suffix = code[len(prefix):]

            if suffix.isdigit():
                highest_number = max(
                    highest_number,
                    int(suffix)
                )

        elif code.isdigit():

            highest_number = max(
                highest_number,
                int(code)
            )

    return f"{prefix}{highest_number + 1}"


def get_active_booking_for_room(room_id):

    return Booking.query.filter(
        Booking.room_id == room_id,
        Booking.is_active.is_(True),
        Booking.booking_status.in_(
            ["Pending", "Confirmed"]
        ),
        Booking.move_out_date.is_(None)
    ).first()

# =========================
# BOOKING LIST
# =========================

@booking_bp.route("/")
@login_required
def list_bookings():

    search = request.args.get("search", "").strip()
    status = request.args.get("status", "").strip()
    from_date = request.args.get("from_date", "").strip()
    to_date = request.args.get("to_date", "").strip()

    query = Booking.query.join(
        Tenant,
        Booking.tenant_id == Tenant.tenant_id
    ).join(
        Room,
        Booking.room_id == Room.room_id
    )

    # Operator access control
    if not current_user.is_admin():
        query = query.filter(
            Booking.created_by == current_user.user_id
        )

    # Search filter
    if search:
        query = query.filter(
            or_(
                Booking.booking_code.ilike(f"%{search}%"),
                Tenant.full_name.ilike(f"%{search}%"),
                Room.room_number.ilike(f"%{search}%")
            )
        )

    # Status filter
    if status in BOOKING_STATUSES:
        query = query.filter(
            Booking.booking_status == status
        )

    # Date filters
    try:

        start_date_filter = None
        end_date_filter = None

        if from_date:
            start_date_filter = parse_date(
                from_date,
                "start date"
            )

        if to_date:
            end_date_filter = parse_date(
                to_date,
                "end date"
            )

        if (
            start_date_filter
            and end_date_filter
            and start_date_filter > end_date_filter
        ):
            raise ValueError(
                "Start date cannot be after end date."
            )

        if start_date_filter:
            query = query.filter(
                Booking.start_date >= start_date_filter
            )

        if end_date_filter:
            query = query.filter(
                Booking.start_date <= end_date_filter
            )

    except ValueError as error:

        flash(str(error), "danger")

        from_date = ""
        to_date = ""

    bookings = query.order_by(
        Booking.created_at.desc()
    ).all()

    # Dashboard statistics
    stats_query = Booking.query

    if not current_user.is_admin():
        stats_query = stats_query.filter_by(
            created_by=current_user.user_id
        )

    return render_template(
        "bookings/list.html",
        bookings=bookings,
        search=search,
        selected_status=status,
        from_date=from_date,
        to_date=to_date,

        total_bookings=stats_query.count(),

        pending_bookings=stats_query.filter_by(
            booking_status="Pending"
        ).count(),

        confirmed_bookings=stats_query.filter_by(
            booking_status="Confirmed"
        ).count(),

        completed_bookings=stats_query.filter_by(
            booking_status="Completed"
        ).count()
    )


# =========================
# ADD BOOKING
# =========================

@booking_bp.route("/add", methods=["GET", "POST"])
@login_required
def add_booking():

    selected_room = None

    # Get room ID from URL or submitted form.
    if request.method == "POST":

        selected_room_id = request.form.get(
            "room_id",
            type=int
        )

    else:

        selected_room_id = request.args.get(
            "room_id",
            type=int
        )

    # Load available rooms.
    room_query = Room.query.filter_by(
        status="Available"
    )

    if not current_user.is_admin():
        room_query = room_query.filter_by(
            created_by=current_user.user_id
        )

    rooms = room_query.order_by(
        Room.room_number
    ).all()

    # Load selected room.
    if selected_room_id:

        try:

            selected_room = get_accessible_room(
                selected_room_id
            )

            if selected_room.status != "Available":

                selected_room = None

                flash(
                    "This room is not available for booking.",
                    "warning"
                )

            elif get_active_booking_for_room(selected_room_id):

                selected_room = None

                flash(
                    "This room already has an active booking.",
                    "warning"
                )

        except ValueError as error:

            flash(
                str(error),
                "danger"
            )

    # =========================
    # SAVE BOOKING
    # =========================

    if request.method == "POST":

        room_id = selected_room_id

        full_name = request.form.get(
            "full_name", ""
        ).strip()

        gender = request.form.get(
            "gender", ""
        ).strip()

        id_card_number = request.form.get(
            "id_card_number", ""
        ).strip()

        phone = request.form.get(
            "phone", ""
        ).strip()

        move_in_input = request.form.get(
            "move_in_date", ""
        ).strip()

        deposit_input = request.form.get(
            "deposit_amount", "0"
        ).strip()

        notes = request.form.get(
            "notes", ""
        ).strip()

        try:

            # Validate required fields.
            if not all([
                room_id,
                full_name,
                gender,
                phone,
                move_in_input
            ]):
                raise ValueError(
                    "Please complete all required fields."
                )

            if gender not in ["Male", "Female", "Other"]:
                raise ValueError(
                    "Please select a valid gender."
                )

            # Lock selected room during booking creation.
            room = get_accessible_room(
                room_id,
                lock=True
            )

            # Check room availability again.
            if room.status != "Available":
                raise ValueError(
                    "This room is no longer available."
                )

            # Prevent duplicate active bookings.
            existing_booking = get_active_booking_for_room(
                room.room_id
            )

            if existing_booking:
                raise ValueError(
                    "This room already has an active booking."
                )

            # Validate move-in date.
            move_in_date = parse_date(
                move_in_input,
                "check-in date"
            )

            if move_in_date < date.today():
                raise ValueError(
                    "Check-in date cannot be in the past."
                )

            # Validate deposit.
            deposit_amount = parse_amount(
                deposit_input or "0",
                "Deposit"
            )

            # Use the room owner's ID as the record owner.
            # This supports Admin creating a booking for an Operator.
            record_owner_id = (
                room.created_by or current_user.user_id
            )

            # Check ID card uniqueness within this operator.
            if id_card_number:

                duplicate_id = Tenant.query.filter_by(
                    created_by=record_owner_id,
                    id_card_number=id_card_number
                ).first()

                if duplicate_id:
                    raise ValueError(
                        "This ID card number is already registered."
                    )

            # Generate operator-specific codes.
            tenant_code = generate_operator_code(
                Tenant,
                "T",
                record_owner_id,
                "tenant_code"
            )

            booking_code = generate_operator_code(
                Booking,
                "B",
                record_owner_id,
                "booking_code"
            )

            monthly_rent = Decimal(
                str(room.monthly_rent)
            )

            # Get initial room meter readings.
            initial_water = Decimal(
                str(room.water_meter_reading or 0)
            )

            initial_electricity = Decimal(
                str(room.electricity_meter_reading or 0)
            )

            # Create tenant.
            tenant = Tenant(
                tenant_code=tenant_code,
                full_name=full_name,
                gender=gender,
                id_card_number=id_card_number or None,
                phone=phone,
                status="Active",
                created_by=record_owner_id
            )

            db.session.add(tenant)
            db.session.flush()

            # Create booking.
            booking = Booking(
                booking_code=booking_code,
                tenant_id=tenant.tenant_id,
                room_id=room.room_id,
                start_date=date.today(),
                move_in_date=move_in_date,
                move_out_date=None,
                monthly_rent=monthly_rent,
                total_amount=Decimal("0.00"),
                deposit_amount=deposit_amount,
                booking_status="Confirmed",
                is_active=True,
                notes=notes or None,
                created_by=record_owner_id,
                move_in_water_reading=initial_water,
                move_in_electricity_reading=initial_electricity
            )

            db.session.add(booking)

            # Update room status.
            room.status = "Occupied"

            # Save tenant, booking, and room status together.
            db.session.commit()

            flash(
                f"Booking {booking.booking_code} created successfully.",
                "success"
            )

            return redirect(
                url_for(
                    "bookings.booking_detail",
                    booking_id=booking.booking_id
                )
            )

        except (ValueError, TypeError, IntegrityError) as error:

            db.session.rollback()

            if isinstance(error, IntegrityError):

                flash(
                    "A duplicate code or record was detected. "
                    "Please try again.",
                    "danger"
                )

            else:

                flash(
                    str(error),
                    "danger"
                )

            # Reload selected room after rollback.
            selected_room = None

            if room_id:

                try:

                    selected_room = get_accessible_room(
                        room_id
                    )

                except (ValueError, TypeError):

                    selected_room = None

            # Reload available room list.
            room_query = Room.query.filter_by(
                status="Available"
            )

            if not current_user.is_admin():
                room_query = room_query.filter_by(
                    created_by=current_user.user_id
                )

            rooms = room_query.order_by(
                Room.room_number
            ).all()

    return render_template(
        "bookings/add.html",
        rooms=rooms,
        selected_room=selected_room
    )

# =========================
# EXPORT BOOKINGS
# =========================

@booking_bp.route("/export", methods=["GET"])
@login_required
def export_bookings():

    search = request.args.get("search", "").strip()
    status = request.args.get("status", "").strip()
    from_date = request.args.get("from_date", "").strip()
    to_date = request.args.get("to_date", "").strip()

    query = Booking.query.join(
        Tenant,
        Booking.tenant_id == Tenant.tenant_id
    ).join(
        Room,
        Booking.room_id == Room.room_id
    )

    # Operator access control
    if not current_user.is_admin():
        query = query.filter(
            Booking.created_by == current_user.user_id
        )

    # Search filter
    if search:
        query = query.filter(
            or_(
                Booking.booking_code.ilike(f"%{search}%"),
                Tenant.full_name.ilike(f"%{search}%"),
                Room.room_number.ilike(f"%{search}%")
            )
        )

    # Status filter
    if status in BOOKING_STATUSES:
        query = query.filter(
            Booking.booking_status == status
        )

    # Date filters
    try:

        start_date_filter = None
        end_date_filter = None

        if from_date:
            start_date_filter = parse_date(
                from_date,
                "start date"
            )

        if to_date:
            end_date_filter = parse_date(
                to_date,
                "end date"
            )

        if (
            start_date_filter
            and end_date_filter
            and start_date_filter > end_date_filter
        ):
            raise ValueError(
                "Start date cannot be after end date."
            )

        if start_date_filter:
            query = query.filter(
                Booking.start_date >= start_date_filter
            )

        if end_date_filter:
            query = query.filter(
                Booking.start_date <= end_date_filter
            )

    except ValueError as error:

        flash(str(error), "danger")

        return redirect(
            url_for("bookings.list_bookings")
        )

    bookings = query.order_by(
        Booking.created_at.desc()
    ).all()

    # Create CSV file
    output = io.StringIO()
    writer = csv.writer(output)

    # CSV headings
    writer.writerow([
        "Booking Code",
        "Tenant Code",
        "Tenant Name",
        "Gender",
        "Phone",
        "ID Card Number",
        "Room Number",
        "Booking Date",
        "Move-in Date",
        "Move-out Date",
        "Monthly Rent",
        "Deposit Amount",
        "Booking Status",
        "Notes"
    ])

    # CSV records
    for booking in bookings:

        writer.writerow([
            booking.booking_code,
            booking.tenant.tenant_code,
            booking.tenant.full_name,
            booking.tenant.gender,
            booking.tenant.phone,
            booking.tenant.id_card_number or "",
            booking.room.room_number,

            booking.start_date.strftime("%Y-%m-%d")
            if booking.start_date else "",

            booking.move_in_date.strftime("%Y-%m-%d")
            if booking.move_in_date else "",

            booking.move_out_date.strftime("%Y-%m-%d")
            if booking.move_out_date else "",

            booking.monthly_rent,
            booking.deposit_amount,
            booking.booking_status,
            booking.notes or ""
        ])

    output.seek(0)

    return Response(
        "\ufeff" + output.getvalue(),
        mimetype="text/csv",
        headers={
            "Content-Disposition":
                "attachment; filename=bookings_export.csv"
        }
    )


# =========================
# BOOKING DETAILS
# =========================

@booking_bp.route("/<int:booking_id>")
@login_required
def booking_detail(booking_id):

    booking = get_accessible_booking(
        booking_id
    )

    return render_template(
        "bookings/detail.html",
        booking=booking
    )


# =========================
# CHECKOUT
# =========================

@booking_bp.route(
    "/<int:booking_id>/checkout",
    methods=["GET", "POST"]
)
@login_required
def checkout(booking_id):

    booking = get_accessible_booking(
        booking_id
    )

    room = booking.room

    if booking.booking_status != "Confirmed":

        flash(
            "Only active confirmed bookings can check out.",
            "warning"
        )

        return redirect(
            url_for(
                "bookings.booking_detail",
                booking_id=booking.booking_id
            )
        )

    if booking.move_out_date is not None:

        flash(
            "This booking has already been checked out.",
            "warning"
        )

        return redirect(
            url_for(
                "bookings.booking_detail",
                booking_id=booking.booking_id
            )
        )

    if room.status not in ["Occupied", "Maintenance"]:

        flash(
            "This room is not currently occupied.",
            "danger"
        )

        return redirect(
            url_for(
                "bookings.booking_detail",
                booking_id=booking.booking_id
            )
        )

    if request.method == "POST":

        try:

            move_out_date = parse_date(
                request.form.get("move_out_date"),
                "checkout date"
            )

            final_water = parse_meter_reading(
                request.form.get("final_water_reading"),
                "Final water reading"
            )

            final_electricity = parse_meter_reading(
                request.form.get("final_electricity_reading"),
                "Final electricity reading"
            )

            if move_out_date < booking.move_in_date:
                raise ValueError(
                    "Checkout date cannot be before the check-in date."
                )

            if (
                booking.move_in_water_reading is None
                or booking.move_in_electricity_reading is None
            ):
                raise ValueError(
                    "Initial meter readings are missing."
                )

            initial_water = Decimal(
                str(booking.move_in_water_reading)
            )

            initial_electricity = Decimal(
                str(booking.move_in_electricity_reading)
            )

            if final_water < initial_water:
                raise ValueError(
                    "Final water reading cannot be lower "
                    "than the initial reading."
                )

            if final_electricity < initial_electricity:
                raise ValueError(
                    "Final electricity reading cannot be lower "
                    "than the initial reading."
                )

            water_usage = final_water - initial_water

            electricity_usage = (
                final_electricity - initial_electricity
            )

            # Prevent duplicate checkout records.
            existing_checkout = Checkout.query.filter_by(
                booking_id=booking.booking_id
            ).first()

            if existing_checkout:
                raise ValueError(
                    "A checkout record already exists for this booking."
                )

            checkout_record = Checkout(
                booking_id=booking.booking_id,
                final_water_reading=final_water,
                final_electricity_reading=final_electricity,
                water_usage=water_usage,
                electricity_usage=electricity_usage,
                notes=request.form.get(
                    "notes", ""
                ).strip() or None,
                created_by=booking.created_by
            )

            # Save actual checkout date.
            booking.move_out_date = move_out_date
            booking.booking_status = "Completed"
            booking.is_active = False

            # Update room meter readings.
            room.water_meter_reading = final_water

            room.electricity_meter_reading = (
                final_electricity
            )

            # Keep Maintenance status if room is under repair.
            if room.status != "Maintenance":
                room.status = "Available"

            # Mark tenant inactive after checkout.
            booking.tenant.status = "Inactive"

            db.session.add(checkout_record)
            db.session.commit()

            flash(
                "Checkout completed successfully.",
                "success"
            )

            return redirect(
                url_for(
                    "bookings.booking_detail",
                    booking_id=booking.booking_id
                )
            )

        except (ValueError, TypeError, IntegrityError) as error:

            db.session.rollback()

            if isinstance(error, IntegrityError):

                flash(
                    "Unable to save checkout information.",
                    "danger"
                )

            else:

                flash(
                    str(error),
                    "danger"
                )

    return render_template(
        "bookings/checkout.html",
        booking=booking
    )


# =========================
# EDIT BOOKING
# =========================

@booking_bp.route(
    "/edit/<int:booking_id>",
    methods=["GET", "POST"]
)
@login_required
def edit_booking(booking_id):

    booking = get_accessible_booking(
        booking_id
    )

    if booking.booking_status != "Confirmed":

        flash(
            "Only active confirmed bookings can be edited.",
            "warning"
        )

        return redirect(
            url_for(
                "bookings.booking_detail",
                booking_id=booking.booking_id
            )
        )

    if request.method == "POST":

        move_in_input = request.form.get(
            "move_in_date", ""
        ).strip()

        deposit_input = request.form.get(
            "deposit_amount", "0"
        ).strip()

        notes = request.form.get(
            "notes", ""
        ).strip()

        try:

            if not move_in_input:
                raise ValueError(
                    "Please enter the check-in date."
                )

            move_in_date = parse_date(
                move_in_input,
                "check-in date"
            )

            if move_in_date < date.today():
                raise ValueError(
                    "Check-in date cannot be in the past."
                )

            deposit_amount = parse_amount(
                deposit_input or "0",
                "Deposit"
            )

            booking.move_in_date = move_in_date
            booking.deposit_amount = deposit_amount
            booking.notes = notes or None

            db.session.commit()

            flash(
                "Booking updated successfully.",
                "success"
            )

            return redirect(
                url_for(
                    "bookings.booking_detail",
                    booking_id=booking.booking_id
                )
            )

        except (ValueError, TypeError, IntegrityError) as error:

            db.session.rollback()

            if isinstance(error, IntegrityError):

                flash(
                    "Unable to update booking.",
                    "danger"
                )

            else:

                flash(
                    str(error),
                    "danger"
                )

    return render_template(
        "bookings/edit.html",
        booking=booking
    )


# =========================
# DELETE BOOKING
# =========================

@booking_bp.route(
    "/delete/<int:booking_id>",
    methods=["POST"]
)
@login_required
def delete_booking(booking_id):

    booking = get_accessible_booking(
        booking_id
    )

    if booking.move_out_date is not None:

        flash(
            "Completed bookings cannot be deleted.",
            "warning"
        )

        return redirect(
            url_for(
                "bookings.booking_detail",
                booking_id=booking.booking_id
            )
        )

    if booking.booking_status == "Confirmed":

        flash(
            "Please cancel the booking instead of deleting "
            "a confirmed booking.",
            "warning"
        )

        return redirect(
            url_for(
                "bookings.booking_detail",
                booking_id=booking.booking_id
            )
        )

    try:

        db.session.delete(booking)

        db.session.commit()

        flash(
            "Booking deleted successfully.",
            "success"
        )

    except IntegrityError:

        db.session.rollback()

        flash(
            "This booking cannot be deleted because "
            "it is linked to other records.",
            "danger"
        )

    return redirect(
        url_for("bookings.list_bookings")
    )


# =========================
# BOOKING HISTORY
# =========================

@booking_bp.route("/history")
@login_required
def booking_history():

    search = request.args.get(
        "search", ""
    ).strip()

    query = Booking.query.join(
        Tenant,
        Booking.tenant_id == Tenant.tenant_id
    ).join(
        Room,
        Booking.room_id == Room.room_id
    ).filter(
        Booking.booking_status.in_(
            ["Cancelled", "Completed"]
        )
    )

    if not current_user.is_admin():
        query = query.filter(
            Booking.created_by == current_user.user_id
        )

    if search:
        query = query.filter(
            or_(
                Booking.booking_code.ilike(f"%{search}%"),
                Tenant.full_name.ilike(f"%{search}%"),
                Room.room_number.ilike(f"%{search}%")
            )
        )

    bookings = query.order_by(
        Booking.updated_at.desc()
    ).all()

    return render_template(
        "bookings/history.html",
        bookings=bookings,
        search=search
    )
