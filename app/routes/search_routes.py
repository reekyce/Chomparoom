
from flask import Blueprint, request, jsonify, url_for
from flask_login import login_required, current_user
from sqlalchemy import or_, cast, String

from app.extensions import db
from app.models.room import Room
from app.models.tenant import Tenant
from app.models.booking import Booking
from app.models.payment import Payment


search_bp = Blueprint(
    "search",
    __name__,
    url_prefix="/search"
)


MAX_RESULTS_PER_CATEGORY = 5
MIN_SEARCH_LENGTH = 2


def get_accessible_rooms():
    query = Room.query

    if not current_user.is_admin():
        query = query.filter(
            Room.created_by == current_user.user_id
        )

    return query


def get_accessible_tenants():
    query = Tenant.query

    if not current_user.is_admin():
        query = query.filter(
            Tenant.created_by == current_user.user_id
        )

    return query


def get_accessible_bookings():
    query = Booking.query

    if not current_user.is_admin():
        query = query.filter(
            Booking.created_by == current_user.user_id
        )

    return query


def get_room_availability(rooms):

    if not rooms:
        return {}

    room_ids = [room.room_id for room in rooms]

    occupied_room_ids = {
        room_id
        for (room_id,) in db.session.query(
            Booking.room_id
        ).filter(
            Booking.room_id.in_(room_ids),
            Booking.booking_status == "Confirmed",
            Booking.is_active.is_(True),
            Booking.move_out_date.is_(None)
        ).distinct().all()
    }

    availability = {}

    for room in rooms:

        if room.status == "Maintenance":
            status = "Maintenance"

        elif room.room_id in occupied_room_ids:
            status = "Occupied"

        elif room.status == "Occupied":
            status = "Occupied"

        else:
            status = "Available"

        availability[room.room_id] = status

    return availability


@search_bp.route("/api")
@login_required
def global_search():

    search_term = request.args.get(
        "q", ""
    ).strip()

    if len(search_term) < MIN_SEARCH_LENGTH:
        return jsonify({
            "rooms": [],
            "tenants": [],
            "bookings": [],
            "invoices": [],
            "total": 0
        })

    search_term = search_term[:100]
    pattern = f"%{search_term}%"

    results = {
        "rooms": [],
        "tenants": [],
        "bookings": [],
        "invoices": []
    }

    # =========================================
    # ROOMS
    # =========================================

    can_view_rooms = (
        current_user.is_admin()
        or current_user.has_permission("room_view")
    )

    if can_view_rooms:

        room_query = get_accessible_rooms().filter(
            or_(
                Room.room_number.ilike(pattern),
                Room.room_name.ilike(pattern),
                cast(Room.floor, String).ilike(pattern)
            )
        )

        matching_rooms = room_query.order_by(
            Room.created_at.desc()
        ).limit(20).all()

        searchable_statuses = [
            "Available",
            "Occupied",
            "Maintenance"
        ]

        matching_statuses = [
            status
            for status in searchable_statuses
            if search_term.lower() in status.lower()
        ]

        if matching_statuses:

            status_rooms = get_accessible_rooms().order_by(
                Room.created_at.desc()
            ).all()

            known_ids = {
                room.room_id for room in matching_rooms
            }

            for room in status_rooms:
                if room.room_id not in known_ids:
                    matching_rooms.append(room)

        room_availability = get_room_availability(
            matching_rooms
        )

        for room in matching_rooms:

            effective_status = room_availability.get(
                room.room_id,
                room.status
            )

            text_matches = (
                search_term.lower() in room.room_number.lower()
                or search_term.lower() in room.room_name.lower()
                or search_term.lower() in str(room.floor)
            )

            status_matches = (
                search_term.lower() in effective_status.lower()
            )

            if not text_matches and not status_matches:
                continue

            results["rooms"].append({
                "title": f"Room {room.room_number}",
                "subtitle": (
                    f"{room.room_name} · Floor {room.floor} · "
                    f"{effective_status}"
                ),
                "url": url_for(
                    "rooms.room_detail",
                    room_id=room.room_id
                ),
                "icon": "bi-door-open"
            })

            if len(results["rooms"]) >= MAX_RESULTS_PER_CATEGORY:
                break

    # =========================================
    # TENANTS
    # =========================================

    tenant_query = get_accessible_tenants().filter(
        or_(
            Tenant.tenant_code.ilike(pattern),
            Tenant.full_name.ilike(pattern),
            Tenant.phone.ilike(pattern),
            Tenant.id_card_number.ilike(pattern)
        )
    )

    matching_tenants = tenant_query.order_by(
        Tenant.created_at.desc()
    ).limit(MAX_RESULTS_PER_CATEGORY).all()

    for tenant in matching_tenants:

        results["tenants"].append({
            "title": tenant.full_name,
            "subtitle": (
                f"{tenant.tenant_code} · {tenant.phone}"
            ),
            "url": url_for(
                "tenants.tenant_detail",
                tenant_id=tenant.tenant_id
            ),
            "icon": "bi-person"
        })

    # =========================================
    # BOOKINGS
    # =========================================

    booking_query = get_accessible_bookings().join(
        Tenant,
        Booking.tenant_id == Tenant.tenant_id
    ).join(
        Room,
        Booking.room_id == Room.room_id
    ).filter(
        or_(
            Booking.booking_code.ilike(pattern),
            Tenant.full_name.ilike(pattern),
            Room.room_number.ilike(pattern)
        )
    )

    matching_bookings = booking_query.order_by(
        Booking.created_at.desc()
    ).limit(MAX_RESULTS_PER_CATEGORY).all()

    for booking in matching_bookings:

        results["bookings"].append({
            "title": booking.booking_code,
            "subtitle": (
                f"{booking.tenant.full_name} · "
                f"Room {booking.room.room_number} · "
                f"{booking.booking_status}"
            ),
            "url": url_for(
                "bookings.booking_detail",
                booking_id=booking.booking_id
            ),
            "icon": "bi-calendar-check"
        })

    # =========================================
    # INVOICES
    # =========================================

    invoice_query = Payment.query.join(
        Booking,
        Payment.booking_id == Booking.booking_id
    ).filter(
        Payment.invoice_number.ilike(pattern)
    )

    # Operators can only search their own payments
    # and their own bookings.
    if not current_user.is_admin():
        invoice_query = invoice_query.filter(
            Payment.created_by == current_user.user_id,
            Booking.created_by == current_user.user_id
        )

    matching_invoices = invoice_query.order_by(
        Payment.payment_id.desc()
    ).limit(MAX_RESULTS_PER_CATEGORY).all()

    for payment in matching_invoices:

        booking = payment.booking

        results["invoices"].append({
            "title": payment.invoice_number,
            "subtitle": (
                f"Booking {booking.booking_code} · "
                f"{booking.tenant.full_name}"
            ),
            "url": url_for(
                "payments.invoice_detail",
                payment_id=payment.payment_id
            ),
            "icon": "bi-receipt"
        })

    # =========================================
    # TOTAL RESULTS
    # =========================================

    total = sum(
        len(category_results)
        for category_results in results.values()
    )

    results["total"] = total

    return jsonify(results)
