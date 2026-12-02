
from app.extensions import db
from app.models.permission import Permission


DEFAULT_PERMISSIONS = [
    # Room
    ("room_view", "View room list and details"),
    ("room_create", "Create new rooms"),
    ("room_edit", "Edit room information"),
    ("room_delete", "Delete rooms"),
    ("room_export", "Export room list to Excel"),

    # Tenant
    ("tenant_view", "View tenant information"),
    ("tenant_create", "Create tenants"),
    ("tenant_edit", "Edit tenant information"),
    ("tenant_delete", "Delete tenants"),
    ("tenant_export", "Export tenant list"),

    # Booking
    ("booking_view", "View bookings"),
    ("booking_create", "Create bookings"),
    ("booking_edit", "Edit bookings"),
    ("booking_delete", "Delete bookings"),
    ("booking_move_in", "Complete tenant move-in"),
    ("booking_checkout", "Process tenant checkout"),

    # Payments and Invoices
    ("payment_view", "View payments"),
    ("payment_create", "Create invoices"),
    ("payment_edit", "Edit draft invoices"),
    ("payment_delete", "Delete payments"),
    ("payment_record", "Record payment transactions"),
    ("payment_confirm", "Confirm payment transactions"),
    ("payment_reverse", "Reverse payment transactions"),
    ("payment_export", "Export payment records"),
    ("invoice_view", "View invoices"),
    ("invoice_issue", "Issue invoices"),
    ("invoice_download", "Download invoice PDFs"),

    # Expenses
    ("expense_view", "View expenses"),
    ("expense_create", "Create expenses"),
    ("expense_edit", "Edit expenses"),
    ("expense_delete", "Delete expenses"),
    ("expense_export", "Export expenses"),

    # Water and Electricity
    ("utility_view", "View utility rates and readings"),
    ("utility_create", "Create utility rates"),
    ("utility_edit", "Edit utility rates"),
    ("utility_delete", "Delete utility rates"),
    ("utility_reading", "Record meter readings"),

    # Reports
    ("report_view", "View reports"),
    ("report_export", "Export reports"),

    # Settings
    ("settings_view", "View settings"),
    ("settings_edit", "Edit account settings"),

    # Invoice Template
    ("invoice_template_view", "View invoice templates"),
    ("invoice_template_edit", "Customize invoice templates"),
]


def seed_permissions():
    """Create missing default permissions without duplicating existing ones."""

    existing_names = {
        name
        for (name,) in db.session.query(
            Permission.permission_name
        ).all()
    }

    new_permissions = []

    for permission_name, description in DEFAULT_PERMISSIONS:
        if permission_name not in existing_names:
            new_permissions.append(
                Permission(
                    permission_name=permission_name,
                    description=description
                )
            )

    if new_permissions:
        db.session.add_all(new_permissions)
        db.session.commit()

    return len(new_permissions)
