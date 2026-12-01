
from datetime import date

from flask import (
    Blueprint,
    render_template,
    redirect,
    url_for,
    flash,
    abort,
    request,
)
from flask_login import login_required, current_user

from app.extensions import db
from app.models.payment import Payment
from app.models.booking import Booking
from app.models.invoice_template import InvoiceTemplate


invoice_bp = Blueprint(
    "invoices",
    __name__,
    url_prefix="/invoices"
)


# ==========================================
# BUILT-IN DESIGNS
# ==========================================

AVAILABLE_DESIGNS = {
    "modern": "Modern",
    "classic": "Classic",
    "minimal": "Minimal",
    "premium": "Premium",
}


def validate_design(design_key):
    """Allow only the four built-in invoice designs."""

    if design_key not in AVAILABLE_DESIGNS:
        abort(404)

    return design_key


# ==========================================
# TEMPLATE OWNER
# ==========================================

def get_template_owner_id():
    """
    Save templates under the currently logged-in account.

    Admin owns templates created by Admin.
    Operators own templates created by themselves.
    """

    return current_user.user_id


# ==========================================
# PAYMENT ACCESS
# ==========================================

def get_accessible_payment(payment_id):
    """
    Admin can access all payments.
    Operators can access only their own bookings.
    """

    query = (
        Payment.query
        .join(
            Booking,
            Payment.booking_id == Booking.booking_id
        )
        .filter(
            Payment.payment_id == payment_id
        )
    )

    if current_user.role != "Admin":
        query = query.filter(
            Booking.created_by == current_user.user_id
        )

    payment = query.first()

    if not payment:
        abort(404)

    return payment


# ==========================================
# INVOICE PREVIEW
# ==========================================

@invoice_bp.route("/<int:payment_id>/preview")
@login_required
def preview_invoice(payment_id):

    payment = get_accessible_payment(payment_id)

    return render_template(
        "invoices/preview.html",
        payment=payment
    )


# ==========================================
# PDF DOWNLOAD
# ==========================================

@invoice_bp.route("/<int:payment_id>/pdf")
@login_required
def download_invoice_pdf(payment_id):

    payment = get_accessible_payment(payment_id)

    # PDF generation will be connected later.

    flash(
        "PDF generation is not configured yet.",
        "info"
    )

    return redirect(
        url_for(
            "invoices.preview_invoice",
            payment_id=payment.payment_id
        )
    )


# ==========================================
# INVOICE TEMPLATE MANAGEMENT
# ==========================================

@invoice_bp.route("/templates")
@login_required
def invoice_templates():

    query = InvoiceTemplate.query

    # Operators can only see their own templates.
    # Admin can see all templates.
    if current_user.role != "Admin":
        query = query.filter_by(
            operator_id=current_user.user_id
        )

    templates = (
        query
        .order_by(
            InvoiceTemplate.is_default.desc(),
            InvoiceTemplate.created_at.desc()
        )
        .all()
    )

    return render_template(
        "invoices/templates.html",
        templates=templates
    )


# ==========================================
# PREVIEW BUILT-IN TEMPLATE
# ==========================================

@invoice_bp.route(
    "/templates/preview/<string:design_key>"
)
@login_required
def preview_template(design_key):

    design_key = validate_design(design_key)

    # Temporary sample information.
    # This is not a real invoice.

    business = {
        "name": "Your Business Name",
        "business_name": "Your Business Name",
        "address": "Your Business Address",
        "phone": "012 345 678",
        "email": "example@email.com",
        "primary_color": "#800000",
    }

    invoice = {
        "invoice_number": "INV-0001",
        "invoice_date": date.today(),
        "due_date": date.today(),
        "tenant_name": "Sample Tenant",
        "tenant_phone": "012 345 678",
        "tenant_address": "Phnom Penh, Cambodia",
        "room_number": "101",
        "subtotal": 150,
        "total": 150,
        "paid_amount": 50,
        "balance": 100,
        "status": "Partially Paid",
        "currency": "USD",
    }

    items = [
        {
            "description": "Monthly Room Rent",
            "quantity": 1,
            "rate": 120,
            "amount": 120,
        },
        {
            "description": "Water and Electricity",
            "quantity": 1,
            "rate": 30,
            "amount": 30,
        },
    ]

    template = {
        "template_name": AVAILABLE_DESIGNS[design_key],
        "design_key": design_key,
        "primary_color": "#800000",
        "language": "en",
        "customization_data": {},
    }

    return render_template(
        f"invoices/designs/{design_key}.html",
        business=business,
        invoice=invoice,
        items=items,
        template=template
    )


# ==========================================
# CUSTOMIZE TEMPLATE
# ==========================================

@invoice_bp.route(
    "/templates/customize/<string:design_key>"
)
@login_required
def customize_template(design_key):

    design_key = validate_design(design_key)

    return render_template(
        "invoices/customize.html",
        design_key=design_key
    )


# ==========================================
# USE AND SAVE BUILT-IN TEMPLATE
# ==========================================

@invoice_bp.route(
    "/templates/use/<string:design_key>",
    methods=["POST"]
)
@login_required
def use_template(design_key):

    design_key = validate_design(design_key)

    owner_id = get_template_owner_id()

    template_name = (
        request.form.get("template_name", "").strip()
        or AVAILABLE_DESIGNS[design_key]
    )

    is_default = (
        request.form.get("is_default") == "on"
    )

    # Check duplicate template name for this account.
    existing = InvoiceTemplate.query.filter_by(
        operator_id=owner_id,
        template_name=template_name
    ).first()

    if existing:
        flash(
            "A template with this name already exists.",
            "warning"
        )

        return redirect(
            url_for(
                "invoices.customize_template",
                design_key=design_key
            )
        )

    try:

        # Only one default template per account.
        if is_default:
            InvoiceTemplate.query.filter_by(
                operator_id=owner_id,
                is_default=True
            ).update(
                {"is_default": False},
                synchronize_session=False
            )

        new_template = InvoiceTemplate(
            operator_id=owner_id,
            template_name=template_name,
            design_key=design_key,
            primary_color="#800000",
            language="en",
            customization_data={},
            is_default=is_default
        )

        db.session.add(new_template)
        db.session.commit()

        flash(
            "Invoice template saved successfully.",
            "success"
        )

    except Exception:
        db.session.rollback()

        flash(
            "Unable to save the invoice template.",
            "danger"
        )

    return redirect(
        url_for("invoices.invoice_templates")
    )
