
"""Add move in and move out dates to bookings

Revision ID: be0e718af38c
Revises: 30f7a8bc8cbe
"""

from alembic import op
import sqlalchemy as sa


revision = "be0e718af38c"
down_revision = "30f7a8bc8cbe"
branch_labels = None
depends_on = None


def upgrade():
    bind = op.get_bind()
    inspector = sa.inspect(bind)

    existing_columns = {
        column["name"]
        for column in inspector.get_columns("bookings")
    }

    if "move_in_date" not in existing_columns:
        op.add_column(
            "bookings",
            sa.Column(
                "move_in_date",
                sa.Date(),
                nullable=True
            )
        )

    inspector = sa.inspect(bind)

    existing_columns = {
        column["name"]
        for column in inspector.get_columns("bookings")
    }

    if "move_out_date" not in existing_columns:
        op.add_column(
            "bookings",
            sa.Column(
                "move_out_date",
                sa.Date(),
                nullable=True
            )
        )


def downgrade():
    raise RuntimeError(
        "Downgrade blocked to preserve existing booking move-in "
        "and move-out dates."
    )
