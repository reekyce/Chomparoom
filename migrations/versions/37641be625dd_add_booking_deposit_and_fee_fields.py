"""Add booking deposit and fee fields."""

from alembic import op
import sqlalchemy as sa

revision = "PUT_GENERATED_REVISION_ID_HERE"
down_revision = "746d8e130248"
branch_labels = None
depends_on = None


def upgrade():
    bind = op.get_bind()
    inspector = sa.inspect(bind)

    existing_columns = {
        column["name"]
        for column in inspector.get_columns("bookings")
    }

    # Deposit amount
    if "deposit_amount" not in existing_columns:
        op.add_column(
            "bookings",
            sa.Column(
                "deposit_amount",
                sa.Numeric(12, 2),
                nullable=False,
                server_default="0"
            )
        )

    # Deposit status
    inspector = sa.inspect(bind)
    existing_columns = {
        column["name"]
        for column in inspector.get_columns("bookings")
    }

    if "deposit_status" not in existing_columns:
        op.add_column(
            "bookings",
            sa.Column(
                "deposit_status",
                sa.String(20),
                nullable=False,
                server_default="Held"
            )
        )

    # Trash fee
    inspector = sa.inspect(bind)
    existing_columns = {
        column["name"]
        for column in inspector.get_columns("bookings")
    }

    if "trash_fee" not in existing_columns:
        op.add_column(
            "bookings",
            sa.Column(
                "trash_fee",
                sa.Numeric(12, 2),
                nullable=False,
                server_default="0"
            )
        )

    # Parking fee
    inspector = sa.inspect(bind)
    existing_columns = {
        column["name"]
        for column in inspector.get_columns("bookings")
    }

    if "parking_fee" not in existing_columns:
        op.add_column(
            "bookings",
            sa.Column(
                "parking_fee",
                sa.Numeric(12, 2),
                nullable=False,
                server_default="0"
            )
        )

    # WiFi fee
    inspector = sa.inspect(bind)
    existing_columns = {
        column["name"]
        for column in inspector.get_columns("bookings")
    }

    if "wifi_fee" not in existing_columns:
        op.add_column(
            "bookings",
            sa.Column(
                "wifi_fee",
                sa.Numeric(12, 2),
                nullable=False,
                server_default="0"
            )
        )

    # Active status
    inspector = sa.inspect(bind)
    existing_columns = {
        column["name"]
        for column in inspector.get_columns("bookings")
    }

    if "is_active" not in existing_columns:
        op.add_column(
            "bookings",
            sa.Column(
                "is_active",
                sa.Boolean(),
                nullable=False,
                server_default=sa.text("1")
            )
        )

    # Create index only if one does not already index is_active
    inspector = sa.inspect(bind)

    active_index_exists = any(
        "is_active" in index.get("column_names", [])
        for index in inspector.get_indexes("bookings")
    )

    if not active_index_exists:
        op.create_index(
            "ix_bookings_is_active",
            "bookings",
            ["is_active"],
            unique=False
        )


def downgrade():
    raise RuntimeError(
        "Downgrade blocked to protect existing booking records."
    )