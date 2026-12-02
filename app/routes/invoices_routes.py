
import os
import uuid
from datetime import date

from flask import (
    Blueprint,
    render_template,
    redirect,
    url_for,
    flash,
    abort,
    request,
    current_app,
)
from flask_login import login_required, current_user
from werkzeug.utils import secure_filename

from app.extensions import db
from app.models.payment import Payment
from app.models.booking import Booking
from app.models.invoice_template import InvoiceTemplate
from app.services.invoice_snapshot_service import issue_invoice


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

DEFAULT_DESIGN_COLORS = {
    "modern": "#800000",
    "classic": "#263B59",
    "minimal": "#222222",
    "premium": "#80632F",
}

DEFAULT_TEMPLATE_NAME = "My Invoice Template"

ALLOWED_IMAGE_EXTENSIONS = {
    "png",
    "jpg",
    "jpeg",
    "webp",
}

MAX_IMAGE_SIZE = 5 * 1024 * 1024


# ==========================================
# DESIGN VALIDATION
# ==========================================

def validate_design(design_key):
    """Allow only the four built-in invoice designs."""

    if design_key not in AVAILABLE_DESIGNS:
        abort(404)

    return design_key


# ==========================================
# DESIGN PRIMARY COLORS
# ==========================================

def get_design_primary_color(invoice_template, design_key):
    """
    Get the saved primary color for a specific design.

    Each design keeps its own independent color.
    """

    design_key = validate_design(design_key)

    if not invoice_template:
        return DEFAULT_DESIGN_COLORS[design_key]

    customization_data = (
        invoice_template.customization_data or {}
    )

    design_colors = customization_data.get(
        "design_colors",
        {}
    )

    saved_color = design_colors.get(design_key)

    if saved_color:
        return saved_color

    # Preserve the existing color for the active design.
    if invoice_template.design_key == design_key:
        return (
            invoice_template.primary_color
            or DEFAULT_DESIGN_COLORS[design_key]
        )

    return DEFAULT_DESIGN_COLORS[design_key]


# ==========================================
# FORM HELPERS
# ==========================================

def get_form_checkbox(name):
    """
    Read checkbox values.

    Supports both value="1" and the default value="on".
    """

    return request.form.get(name) in {
        "1",
        "on",
        "true",
    }


# ==========================================
# TEMPLATE OWNER
# ==========================================

def get_template_owner_id():
    """
    Admin and Operators each own their own templates.
    """

    return current_user.user_id


def get_active_template(owner_id=None):
    """
    Get the account's existing invoice template.

    Priority:
    1. Currently active template.
    2. Template named 'My Invoice Template'.
    3. Most recently updated template.
    """

    if owner_id is None:
        owner_id = get_template_owner_id()

    active_template = (
        InvoiceTemplate.query
        .filter_by(
            operator_id=owner_id,
            is_default=True
        )
        .order_by(
            InvoiceTemplate.updated_at.desc(),
            InvoiceTemplate.template_id.desc()
        )
        .first()
    )

    if active_template:
        return active_template

    existing_template = (
        InvoiceTemplate.query
        .filter_by(
            operator_id=owner_id,
            template_name=DEFAULT_TEMPLATE_NAME
        )
        .order_by(
            InvoiceTemplate.updated_at.desc(),
            InvoiceTemplate.template_id.desc()
        )
        .first()
    )

    if existing_template:
        return existing_template

    return (
        InvoiceTemplate.query
        .filter_by(operator_id=owner_id)
        .order_by(
            InvoiceTemplate.updated_at.desc(),
            InvoiceTemplate.template_id.desc()
        )
        .first()
    )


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


def get_payment_template(payment):
    """
    Use the template belonging to the booking owner.

    When Admin views an Operator's payment,
    the Operator's template must be used.
    """

    booking = Booking.query.filter_by(
        booking_id=payment.booking_id
    ).first()

    if not booking:
        return None

    return get_active_template(booking.created_by)


# ==========================================
# SAMPLE INVOICE DATA
# ==========================================

def get_sample_invoice_data(invoice_template=None):
    """
    Create sample invoice data for template previews.
    """

    if invoice_template:

        business = {
            "name": (
                invoice_template.business_name
                or "Your Business Name"
            ),
            "business_name": (
                invoice_template.business_name
                or "Your Business Name"
            ),
            "address": (
                invoice_template.business_address
                or "Your Business Address"
            ),
            "phone": (
                invoice_template.business_phone
                or "012 345 678"
            ),
            "email": (
                invoice_template.business_email
                or "example@email.com"
            ),
            "primary_color": (
                invoice_template.primary_color
                or "#800000"
            ),
            "logo_path": invoice_template.logo_path,
        }

        template = {
            "template_name": invoice_template.template_name,
            "design_key": invoice_template.design_key,
            "primary_color": invoice_template.primary_color,
            "language": invoice_template.language,
            "logo_path": invoice_template.logo_path,
            "customization_data": (
                invoice_template.customization_data or {}
            ),
        }

    else:

        business = {
            "name": "Your Business Name",
            "business_name": "Your Business Name",
            "address": "Your Business Address",
            "phone": "012 345 678",
            "email": "example@email.com",
            "primary_color": "#800000",
            "logo_path": None,
        }

        template = {
            "template_name": "Sample Template",
            "design_key": "modern",
            "primary_color": "#800000",
            "language": "en",
            "logo_path": None,
            "customization_data": {},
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

    return business, invoice, items, template


# ==========================================
# RENDER DESIGN PREVIEW
# ==========================================

def render_design_preview(design_key, invoice_template=None):
    """
    Render the selected invoice design
    using that design's own primary color.
    """

    design_key = validate_design(design_key)

    business, invoice, items, template = (
        get_sample_invoice_data(invoice_template)
    )

    primary_color = get_design_primary_color(
        invoice_template,
        design_key
    )

    template["design_key"] = design_key
    template["primary_color"] = primary_color

    business["primary_color"] = primary_color

    design_template = (
        f"invoices/designs/{design_key}.html"
    )

    return render_template(
        design_template,
        business=business,
        invoice=invoice,
        items=items,
        template=template,
        design_key=design_key
    )


# ==========================================
# INVOICE PREVIEW
# ==========================================

@invoice_bp.route("/<int:payment_id>/preview")
@login_required
def preview_invoice(payment_id):

    payment = get_accessible_payment(payment_id)

    invoice_template = get_payment_template(payment)

    return render_template(
        "invoices/preview.html",
        payment=payment,
        invoice_template=invoice_template
    )


# ==========================================
# ISSUE INVOICE
# ==========================================

@invoice_bp.route(
    "/<int:payment_id>/issue",
    methods=["POST"]
)
@login_required
def issue_invoice_route(payment_id):

    payment = get_accessible_payment(payment_id)

    if payment.invoice_status == "Issued":
        flash(
            "This invoice has already been issued.",
            "info"
        )
        return redirect(
            url_for(
                "invoices.preview_invoice",
                payment_id=payment.payment_id
            )
        )

    try:
        issue_invoice(payment)

        db.session.commit()

        flash(
            "Invoice issued successfully. Its original details and design have been saved.",
            "success"
        )

    except ValueError as error:

        db.session.rollback()

        flash(str(error), "warning")

    except Exception:

        db.session.rollback()

        current_app.logger.exception(
            "Unable to issue invoice."
        )

        flash(
            "Unable to issue this invoice. Please try again.",
            "danger"
        )

    return redirect(
        url_for(
            "invoices.preview_invoice",
            payment_id=payment.payment_id
        )
    )
    
    
# ==========================================
# PDF DOWNLOAD
# ==========================================

@invoice_bp.route("/<int:payment_id>/pdf")
@login_required
def download_invoice_pdf(payment_id):

    payment = get_accessible_payment(payment_id)

    invoice_template = get_payment_template(payment)

    # PDF generation will be connected later.
    # It must use the invoice's saved snapshot,
    # not the account's current active template.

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

    owner_id = get_template_owner_id()

    active_template = get_active_template(owner_id)

    show_designs = (
        active_template is None
        or request.args.get("change") == "1"
    )

    templates = (
        [active_template]
        if active_template
        else []
    )

    return render_template(
        "invoices/templates.html",
        templates=templates,
        active_template=active_template,
        show_designs=show_designs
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

    # Use the current account's template settings.
    active_template = get_active_template()

    return render_design_preview(
        design_key,
        active_template
    )


# ==========================================
# PREVIEW ACTIVE TEMPLATE
# ==========================================

@invoice_bp.route("/templates/preview-active")
@login_required
def preview_active_template():

    active_template = get_active_template()

    if not active_template:
        return redirect(
            url_for("invoices.invoice_templates")
        )

    return render_design_preview(
        active_template.design_key,
        active_template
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

    owner_id = get_template_owner_id()

    active_template = get_active_template(owner_id)

    selected_primary_color = get_design_primary_color(
        active_template,
        design_key
    )

    return render_template(
        "invoices/customize.html",
        design_key=design_key,
        active_template=active_template,
        selected_primary_color=selected_primary_color
    )


# ==========================================
# IMAGE UPLOAD
# ==========================================


def save_template_image(file, owner_id, image_type, require_qr=False):
    """
    Save an uploaded template image.

    When require_qr=True, verify that the image contains
    a readable QR code before saving it.
    """

    if not file or not file.filename:
        return None

    filename = secure_filename(file.filename)

    if "." not in filename:
        raise ValueError("Invalid image filename.")

    extension = filename.rsplit(".", 1)[1].lower()

    if extension not in ALLOWED_IMAGE_EXTENSIONS:
        raise ValueError(
            "Only PNG, JPG, JPEG and WEBP images are allowed."
        )

    image_data = file.stream.read(MAX_IMAGE_SIZE + 1)

    if len(image_data) > MAX_IMAGE_SIZE:
        raise ValueError(
            "Each image must be 5 MB or smaller."
        )

    if not image_data:
        raise ValueError(
            "The uploaded image is empty."
        )

    # ======================================
    # CHECK ACTUAL IMAGE CONTENT
    # ======================================

    try:
        from PIL import Image
        from io import BytesIO

        image = Image.open(BytesIO(image_data))
        image.verify()

    except Exception:
        raise ValueError(
            "Invalid image file. Please upload a valid image."
        )

    # ======================================
    # VERIFY QR CODE
    # ======================================

    if require_qr:

        try:
            import cv2
            import numpy as np

            image_array = np.frombuffer(
                image_data,
                dtype=np.uint8
            )

            decoded_image = cv2.imdecode(
                image_array,
                cv2.IMREAD_COLOR
            )

            if decoded_image is None:
                raise ValueError()

            detector = cv2.QRCodeDetector()

            qr_data, points, _ = detector.detectAndDecode(
                decoded_image
            )

            qr_found = bool(qr_data and qr_data.strip())

            # Also check for multiple QR codes.
            if not qr_found and hasattr(
                detector,
                "detectAndDecodeMulti"
            ):
                result = detector.detectAndDecodeMulti(
                    decoded_image
                )

                if result and result[0]:
                    decoded_values = result[1]

                    qr_found = any(
                        value and value.strip()
                        for value in decoded_values
                    )

            if not qr_found:
                raise ValueError(
                    "Invalid QR Code. Please upload a clear, readable payment QR Code."
                )

        except ValueError:
            raise

        except ImportError:
            raise ValueError(
                "QR validation is not installed. Please install the required packages."
            )

        except Exception:
            raise ValueError(
                "Unable to verify the QR Code. Please upload a clear payment QR image."
            )

    # ======================================
    # SAVE IMAGE
    # ======================================

    upload_folder = os.path.join(
        current_app.root_path,
        "static",
        "uploads",
        "invoice_templates",
        str(owner_id)
    )

    os.makedirs(
        upload_folder,
        exist_ok=True
    )

    unique_filename = (
        f"{image_type}_{uuid.uuid4().hex}.{extension}"
    )

    file_path = os.path.join(
        upload_folder,
        unique_filename
    )

    with open(file_path, "wb") as image_file:
        image_file.write(image_data)

    relative_path = (
        f"uploads/invoice_templates/"
        f"{owner_id}/{unique_filename}"
    )

    return relative_path



def delete_uploaded_template_images(paths):
    """
    Delete newly uploaded files if saving the template fails.
    """

    for relative_path in paths:

        if not relative_path:
            continue

        file_path = os.path.join(
            current_app.root_path,
            "static",
            relative_path
        )

        try:
            if os.path.isfile(file_path):
                os.remove(file_path)

        except OSError:
            current_app.logger.exception(
                "Unable to remove unused invoice template image."
            )


# ==========================================
# SAVE / UPDATE ACTIVE TEMPLATE
# ==========================================

@invoice_bp.route(
    "/templates/use/<string:design_key>",
    methods=["POST"]
)
@login_required
def use_template(design_key):

    design_key = validate_design(design_key)

    owner_id = get_template_owner_id()

    active_template = get_active_template(owner_id)

    # Keep one stable template record per account.
    template_name = DEFAULT_TEMPLATE_NAME

    primary_color = (
        request.form.get(
            "primary_color",
            DEFAULT_DESIGN_COLORS[design_key]
        ).strip()
    )

    language = (
        request.form.get("language", "en").strip()
    )

    # ======================================
    # VALIDATE SETTINGS
    # ======================================

    if language not in {"en", "km", "both"}:
        language = "en"

    valid_hex_color = (
        len(primary_color) == 7
        and primary_color.startswith("#")
        and all(
            char in "0123456789abcdefABCDEF"
            for char in primary_color[1:]
        )
    )

    if not valid_hex_color:

        flash(
            "Please select a valid primary color.",
            "warning"
        )

        return redirect(
            url_for(
                "invoices.customize_template",
                design_key=design_key
            )
        )

    # ======================================
    # CUSTOMIZATION SETTINGS
    # ======================================

    customization_data = (
        dict(active_template.customization_data or {})
        if active_template
        else {}
    )

    # Each design has its own saved color.
    design_colors = dict(
        customization_data.get("design_colors", {})
    )

    # Set defaults for designs without saved colors.
    for key, default_color in DEFAULT_DESIGN_COLORS.items():
        design_colors.setdefault(
            key,
            default_color
        )

    # Preserve the old active design's color
    # when migrating an older template record.
    if active_template:

        old_design = active_template.design_key

        old_saved_colors = (
            customization_data.get("design_colors", {})
        )

        if (
            old_design in DEFAULT_DESIGN_COLORS
            and old_design not in old_saved_colors
        ):
            design_colors[old_design] = (
                active_template.primary_color
                or DEFAULT_DESIGN_COLORS[old_design]
            )

    # Update only the selected design's color.
    design_colors[design_key] = primary_color

    customization_data["design_colors"] = design_colors

    # ======================================
    # OTHER CUSTOMIZATION SETTINGS
    # ======================================

    customization_data.update({

        "footer_text": request.form.get(
            "footer_text",
            ""
        ).strip(),

        "show_tenant_phone": get_form_checkbox(
            "show_tenant_phone"
        ),

        "show_tenant_address": get_form_checkbox(
            "show_tenant_address"
        ),

        "show_room_number": get_form_checkbox(
            "show_room_number"
        ),

        "show_payment_status": get_form_checkbox(
            "show_payment_status"
        ),

        "show_paid_amount": get_form_checkbox(
            "show_paid_amount"
        ),

        "show_balance": get_form_checkbox(
            "show_balance"
        ),

        "show_usd_qr": get_form_checkbox(
            "show_usd_qr"
        ),

        "show_khr_qr": get_form_checkbox(
            "show_khr_qr"
        ),

    })

    uploaded_paths = []

    try:

        # ==================================
        # UPLOAD LOGO
        # ==================================

        logo_path = save_template_image(
            request.files.get("logo"),
            owner_id,
            "logo"
        )

        if logo_path:
            uploaded_paths.append(logo_path)

        # ==================================
        # UPLOAD USD QR
        # ==================================

        usd_qr_path = save_template_image(
            request.files.get("usd_qr_code"),
            owner_id,
            "usd_qr",
            require_qr=True
        )

        if usd_qr_path:

            uploaded_paths.append(usd_qr_path)

            customization_data["usd_qr_path"] = (
                usd_qr_path
            )

        # ==================================
        # UPLOAD KHR QR
        # ==================================

        khr_qr_path = save_template_image(
            request.files.get("khr_qr_code"),
            owner_id,
            "khr_qr",
            require_qr=True
        )

        if khr_qr_path:

            uploaded_paths.append(khr_qr_path)

            customization_data["khr_qr_path"] = (
                khr_qr_path
            )

        # ==================================
        # KEEP EXISTING LOGO
        # ==================================

        final_logo_path = (
            logo_path
            or (
                active_template.logo_path
                if active_template
                else None
            )
        )

        # ==================================
        # UPDATE EXISTING TEMPLATE
        # ==================================

        if active_template:

            # Update the existing row.
            # Do not create another row when switching designs.

            active_template.template_name = template_name

            active_template.design_key = design_key

            active_template.primary_color = primary_color

            active_template.language = language

            active_template.business_name = (
                request.form.get(
                    "business_name",
                    ""
                ).strip()
            )

            active_template.business_address = (
                request.form.get(
                    "business_address",
                    ""
                ).strip()
            )

            active_template.business_phone = (
                request.form.get(
                    "business_phone",
                    ""
                ).strip()
            )

            active_template.business_email = (
                request.form.get(
                    "business_email",
                    ""
                ).strip()
            )

            active_template.logo_path = final_logo_path

            active_template.customization_data = (
                customization_data
            )

            active_template.is_default = True

        else:

            # ==================================
            # CREATE FIRST TEMPLATE
            # ==================================

            new_template = InvoiceTemplate(
                operator_id=owner_id,
                template_name=template_name,
                design_key=design_key,

                business_name=request.form.get(
                    "business_name",
                    ""
                ).strip(),

                business_address=request.form.get(
                    "business_address",
                    ""
                ).strip(),

                business_phone=request.form.get(
                    "business_phone",
                    ""
                ).strip(),

                business_email=request.form.get(
                    "business_email",
                    ""
                ).strip(),

                logo_path=final_logo_path,

                primary_color=primary_color,

                language=language,

                customization_data=customization_data,

                is_default=True
            )

            db.session.add(new_template)

        # ======================================
        # SET ONLY ONE ACTIVE TEMPLATE
        # ======================================

        if active_template:

            (
                InvoiceTemplate.query
                .filter(
                    InvoiceTemplate.operator_id == owner_id,
                    InvoiceTemplate.template_id
                    != active_template.template_id
                )
                .update(
                    {"is_default": False},
                    synchronize_session=False
                )
            )

        else:

            (
                InvoiceTemplate.query
                .filter_by(
                    operator_id=owner_id,
                    is_default=True
                )
                .update(
                    {"is_default": False},
                    synchronize_session=False
                )
            )

        # ======================================
        # SAVE TO DATABASE
        # ======================================

        db.session.commit()

        flash(
            f"{AVAILABLE_DESIGNS[design_key]} invoice template saved successfully.",
            "success"
        )

        return redirect(
            url_for("invoices.invoice_templates")
        )

    except ValueError as error:

        db.session.rollback()

        delete_uploaded_template_images(
            uploaded_paths
        )

        flash(
            str(error),
            "warning"
        )

    except Exception:

        db.session.rollback()

        delete_uploaded_template_images(
            uploaded_paths
        )

        current_app.logger.exception(
            "Unable to save invoice template."
        )

        flash(
            "Unable to save the invoice template. Please try again.",
            "danger"
        )

    return redirect(
        url_for(
            "invoices.customize_template",
            design_key=design_key
        )
    )
