
"""Create payment and invoice table

Revision ID: ee2e4ab12839
Revises: 5ab3ab8e02e9
"""

from alembic import op
import sqlalchemy as sa

revision = "ee2e4ab12839"
down_revision = "5ab3ab8e02e9"
branch_labels = None
depends_on = None


def upgrade():
    bind = op.get_bind()
    inspector = sa.inspect(bind)

    # Preserve the existing payments table and its records.
    if not inspector.has_table("payments"):
        op.create_table(
            "payments",
            sa.Column("payment_id", sa.Integer(), primary_key=True),
            sa.Column("invoice_number", sa.String(30), nullable=False),
            sa.Column(
                "booking_id",
                sa.Integer(),
                sa.ForeignKey("bookings.booking_id"),
                nullable=False
            ),
            sa.Column("invoice_date", sa.Date(), nullable=False),
            sa.Column("due_date", sa.Date(), nullable=True),
            sa.Column("period_start", sa.Date(), nullable=True),
            sa.Column("period_end", sa.Date(), nullable=True),
            sa.Column("room_rent", sa.Numeric(10, 2), nullable=False),
            sa.Column("water_usage", sa.Numeric(10, 3), nullable=False),
            sa.Column("water_rate", sa.Numeric(10, 2), nullable=False),
            sa.Column("water_charge", sa.Numeric(10, 2), nullable=False),
            sa.Column("electricity_usage", sa.Numeric(10, 2), nullable=False),
            sa.Column("electricity_rate", sa.Numeric(10, 2), nullable=False),
            sa.Column("electricity_charge", sa.Numeric(10, 2), nullable=False),
            sa.Column("garbage_rate", sa.Numeric(10, 2), nullable=False),
            sa.Column("garbage_charge", sa.Numeric(10, 2), nullable=False),
            sa.Column("total_amount", sa.Numeric(10, 2), nullable=False),
            sa.Column("payment_method", sa.String(30), nullable=True),
            sa.Column("payment_status", sa.String(20), nullable=False),
            sa.Column("payment_date", sa.DateTime(), nullable=True),
            sa.Column("notes", sa.Text(), nullable=True),
            sa.Column("created_at", sa.DateTime(), nullable=False),
            sa.Column("updated_at", sa.DateTime(), nullable=False),
        )

    # Create the unique invoice index only if it is missing.
    inspector = sa.inspect(bind)
    indexes = {
        index["name"]
        for index in inspector.get_indexes("payments")
    }

    if "ix_payments_invoice_number" not in indexes:
        op.create_index(
            "ix_payments_invoice_number",
            "payments",
            ["invoice_number"],
            unique=True
        )


def downgrade():
    # Protect existing payment and invoice records.
    raise RuntimeError(
        "Downgrade blocked to protect existing payment records."
    )
