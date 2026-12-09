
from datetime import datetime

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
from sqlalchemy.exc import IntegrityError

from app.extensions import db
from app.models.tenant import Tenant
from app.models.booking import Booking
from app.models.payment import Payment


tenant_bp = Blueprint(
    "tenants",
    __name__,
    url_prefix="/tenants"
)


# =========================
# ACCESS CONTROL
# =========================

def get_accessible_tenant(tenant_id):

    query = Tenant.query.filter_by(
        tenant_id=tenant_id
    )

    if not current_user.is_admin():
        query = query.filter_by(
            created_by=current_user.user_id
        )

    tenant = query.first()

    if tenant is None:
        abort(404)

    return tenant


# =========================
# TENANT LIST
# =========================

@tenant_bp.route("/")
@login_required
def list_tenants():

    search = request.args.get("search", "").strip()
    status = request.args.get("status", "").strip()

    # =========================
    # TENANT QUERY
    # =========================

    query = Tenant.query

    if not current_user.is_admin():
        query = query.filter_by(
            created_by=current_user.user_id
        )

    if search:
        query = query.filter(
            Tenant.tenant_code.ilike(f"%{search}%") |
            Tenant.full_name.ilike(f"%{search}%") |
            Tenant.phone.ilike(f"%{search}%")
        )

    if status in ["Active", "Inactive"]:
        query = query.filter_by(status=status)

    tenants = query.order_by(
        Tenant.created_at.desc()
    ).all()

    # =========================
    # CURRENT TENANT BOOKINGS
    # =========================

    tenant_ids = [
        tenant.tenant_id for tenant in tenants
    ]

    current_bookings = {}

    if tenant_ids:

        booking_query = Booking.query.filter(
            Booking.tenant_id.in_(tenant_ids),
            Booking.is_active.is_(True),
            Booking.booking_status == "Confirmed",
            Booking.is_move_in_completed.is_(True),
            Booking.actual_move_in_date.isnot(None),
            Booking.move_out_date.is_(None)
        )

        # Operators can only access their own bookings.
        if not current_user.is_admin():
            booking_query = booking_query.filter_by(
                created_by=current_user.user_id
            )

        bookings = booking_query.order_by(
            Booking.actual_move_in_date.desc(),
            Booking.booking_id.desc()
        ).all()

        for booking in bookings:
            if booking.tenant_id not in current_bookings:
                current_bookings[booking.tenant_id] = booking

    # =========================
    # TENANT STATISTICS
    # =========================

    stats_query = Tenant.query

    if not current_user.is_admin():
        stats_query = stats_query.filter_by(
            created_by=current_user.user_id
        )

    active_tenants = stats_query.filter_by(
        status="Active"
    ).count()

    inactive_tenants = stats_query.filter_by(
        status="Inactive"
    ).count()

    # =========================
    # RENDER PAGE
    # =========================

    return render_template(
        "tenants/list.html",
        tenants=tenants,
        current_bookings=current_bookings,
        search=search,
        selected_status=status,
        total_tenants=stats_query.count(),
        active_tenants=active_tenants,
        inactive_tenants=inactive_tenants
    )


# =========================
# ADD TENANT
# =========================

@tenant_bp.route("/add", methods=["GET", "POST"])
@login_required
def add_tenant():

    if request.method == "POST":

        tenant_code = request.form.get("tenant_code", "").strip()
        full_name = request.form.get("full_name", "").strip()
        gender = request.form.get("gender", "").strip()
        dob_input = request.form.get("date_of_birth", "").strip()
        phone = request.form.get("phone", "").strip()
        email = request.form.get("email", "").strip().lower()
        address = request.form.get("address", "").strip()
        id_card_number = request.form.get("id_card_number", "").strip()
        status = request.form.get("status", "Active").strip()

        if not all([tenant_code, full_name, gender, phone]):
            flash("Please complete all required fields.", "warning")
            return render_template("tenants/add.html")

        if gender not in ["Male", "Female", "Other"]:
            flash("Please select a valid gender.", "danger")
            return render_template("tenants/add.html")

        if status not in ["Active", "Inactive"]:
            flash("Please select a valid status.", "danger")
            return render_template("tenants/add.html")

        date_of_birth = None

        if dob_input:
            try:
                date_of_birth = datetime.strptime(
                    dob_input, "%Y-%m-%d"
                ).date()

                if date_of_birth > datetime.today().date():
                    raise ValueError

            except ValueError:
                flash("Please enter a valid date of birth.", "danger")
                return render_template("tenants/add.html")

        tenant = Tenant(
            tenant_code=tenant_code,
            full_name=full_name,
            gender=gender,
            date_of_birth=date_of_birth,
            phone=phone,
            email=email or None,
            address=address or None,
            id_card_number=id_card_number or None,
            status=status,
            created_by=current_user.user_id
        )

        try:
            db.session.add(tenant)
            db.session.commit()

            flash("Tenant added successfully.", "success")

            return redirect(
                url_for("tenants.list_tenants")
            )

        except IntegrityError:
            db.session.rollback()

            flash(
                "Tenant code or ID card number already exists.",
                "danger"
            )

    return render_template("tenants/add.html")


# =========================
# VIEW TENANT DETAILS
# =========================

@tenant_bp.route("/<int:tenant_id>")
@login_required
def tenant_detail(tenant_id):
    tenant = get_accessible_tenant(tenant_id)

    # Find the tenant's current active booking
    booking_query = Booking.query.filter(
        Booking.tenant_id == tenant.tenant_id,
        Booking.is_active.is_(True),
        Booking.booking_status == "Confirmed",
        Booking.is_move_in_completed.is_(True),
        Booking.actual_move_in_date.isnot(None),
        Booking.move_out_date.is_(None)
    )

    if not current_user.is_admin():
        booking_query = booking_query.filter_by(
            created_by=current_user.user_id
        )

    current_booking = booking_query.order_by(
        Booking.actual_move_in_date.desc(),
        Booking.booking_id.desc()
    ).first()

    # Get all invoices belonging to this tenant's bookings
    payment_query = (
        Payment.query
        .join(Booking, Payment.booking_id == Booking.booking_id)
        .filter(Booking.tenant_id == tenant.tenant_id)
    )

    # Operators can only view their own booking invoices
    if not current_user.is_admin():
        payment_query = payment_query.filter(
            Booking.created_by == current_user.user_id
        )

    payment_history = payment_query.order_by(
        Payment.invoice_date.desc(),
        Payment.payment_id.desc()
    ).all()

    return render_template(
        "tenants/detail.html",
        tenant=tenant,
        current_booking=current_booking,
        payment_history=payment_history
    )
    
    
# =========================
# EDIT TENANT
# =========================

@tenant_bp.route("/edit/<int:tenant_id>", methods=["GET", "POST"])
@login_required
def edit_tenant(tenant_id):

    tenant = get_accessible_tenant(tenant_id)

    if request.method == "POST":

        tenant_code = request.form.get("tenant_code", "").strip()
        full_name = request.form.get("full_name", "").strip()
        gender = request.form.get("gender", "").strip()
        dob_input = request.form.get("date_of_birth", "").strip()
        phone = request.form.get("phone", "").strip()
        email = request.form.get("email", "").strip().lower()
        address = request.form.get("address", "").strip()
        id_card_number = request.form.get("id_card_number", "").strip()
        status = request.form.get("status", "").strip()

        if not all([tenant_code, full_name, gender, phone]):
            flash("Please complete all required fields.", "warning")

        elif gender not in ["Male", "Female", "Other"]:
            flash("Please select a valid gender.", "danger")

        elif status not in ["Active", "Inactive"]:
            flash("Please select a valid status.", "danger")

        else:
            date_of_birth = None
            valid_form = True

            if dob_input:
                try:
                    date_of_birth = datetime.strptime(
                        dob_input, "%Y-%m-%d"
                    ).date()

                    if date_of_birth > datetime.today().date():
                        raise ValueError

                except ValueError:
                    flash("Please enter a valid date of birth.", "danger")
                    valid_form = False

            if valid_form:

                duplicate_code_query = Tenant.query.filter(
                    Tenant.tenant_code == tenant_code,
                    Tenant.tenant_id != tenant_id
                )

                duplicate_id_query = Tenant.query.filter(
                    Tenant.id_card_number == id_card_number,
                    Tenant.tenant_id != tenant_id
                ) if id_card_number else None

                duplicate_code = duplicate_code_query.first()

                duplicate_id = (
                    duplicate_id_query.first()
                    if duplicate_id_query is not None
                    else None
                )

                if duplicate_code:
                    flash("This tenant code already exists.", "danger")

                elif duplicate_id:
                    flash("This ID card number already exists.", "danger")

                else:
                    tenant.tenant_code = tenant_code
                    tenant.full_name = full_name
                    tenant.gender = gender
                    tenant.date_of_birth = date_of_birth
                    tenant.phone = phone
                    tenant.email = email or None
                    tenant.address = address or None
                    tenant.id_card_number = id_card_number or None
                    tenant.status = status

                    try:
                        db.session.commit()

                        flash("Tenant updated successfully.", "success")

                        return redirect(
                            url_for("tenants.list_tenants")
                        )

                    except IntegrityError:
                        db.session.rollback()

                        flash(
                            "Tenant code or ID card number already exists.",
                            "danger"
                        )

    return render_template(
        "tenants/edit.html",
        tenant=tenant
    )


# =========================
# DELETE TENANT
# =========================

@tenant_bp.route("/delete/<int:tenant_id>", methods=["POST"])
@login_required
def delete_tenant(tenant_id):

    tenant = get_accessible_tenant(tenant_id)

    try:
        db.session.delete(tenant)
        db.session.commit()

        flash("Tenant deleted successfully.", "success")

    except IntegrityError:
        db.session.rollback()

        flash(
            "This tenant cannot be deleted because it is linked to other records.",
            "danger"
        )

    return redirect(
        url_for("tenants.list_tenants")
    )