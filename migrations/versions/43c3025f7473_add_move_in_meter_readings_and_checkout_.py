
"""Add move in meter readings and checkout records

Revision ID: 43c3025f7473
Revises: be0e718af38c
"""

from alembic import op
import sqlalchemy as sa


revision = "43c3025f7473"
down_revision = "be0e718af38c"
branch_labels = None
depends_on = None


def upgrade():
    bind = op.get_bind()

    # ------------------------------------------------
    # CREATE CHECKOUTS TABLE IF MISSING
    # ------------------------------------------------

    inspector = sa.inspect(bind)

    if not inspector.has_table("checkouts"):
        op.create_table(
            "checkouts",

            sa.Column(
                "checkout_id",
                sa.Integer(),
                primary_key=True
            ),

            sa.Column(
                "booking_id",
                sa.Integer(),
                sa.ForeignKey(
                    "bookings.booking_id",
                    name="fk_checkouts_booking_id"
                ),
                nullable=False,
                unique=True
            ),

            sa.Column(
                "final_water_reading",
                sa.Numeric(10, 2),
                nullable=False
            ),

            sa.Column(
                "final_electricity_reading",
                sa.Numeric(10, 2),
                nullable=False
            ),

            sa.Column(
                "water_usage",
                sa.Numeric(10, 2),
                nullable=False
            ),

            sa.Column(
                "electricity_usage",
                sa.Numeric(10, 2),
                nullable=False
            ),

            sa.Column(
                "notes",
                sa.Text(),
                nullable=True
            ),

            sa.Column(
                "created_by",
                sa.Integer(),
                sa.ForeignKey(
                    "users.user_id",
                    name="fk_checkouts_created_by"
                ),
                nullable=True
            ),

            sa.Column(
                "created_at",
                sa.DateTime(),
                nullable=False
            )
        )

    # ------------------------------------------------
    # ADD MOVE-IN METER READINGS IF MISSING
    # ------------------------------------------------

    inspector = sa.inspect(bind)

    booking_columns = {
        column["name"]
        for column in inspector.get_columns("bookings")
    }

    if "move_in_water_reading" not in booking_columns:
        op.add_column(
            "bookings",
            sa.Column(
                "move_in_water_reading",
                sa.Numeric(10, 2),
                nullable=True
            )
        )

    # Refresh schema information.
    inspector = sa.inspect(bind)

    booking_columns = {
        column["name"]
        for column in inspector.get_columns("bookings")
    }

    if "move_in_electricity_reading" not in booking_columns:
        op.add_column(
            "bookings",
            sa.Column(
                "move_in_electricity_reading",
                sa.Numeric(10, 2),
                nullable=True
            )
        )


def downgrade():
    # Preserve existing checkout records and meter readings.
    raise RuntimeError(
        "Downgrade blocked to protect existing checkout records "
        "and booking meter readings."
    )
