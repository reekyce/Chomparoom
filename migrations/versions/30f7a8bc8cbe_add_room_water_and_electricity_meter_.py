
"""Add room water and electricity meter readings"""

from alembic import op
import sqlalchemy as sa


revision = "30f7a8bc8cbe"
down_revision = "c314eb8626ab"
branch_labels = None
depends_on = None


def upgrade():
    bind = op.get_bind()
    inspector = sa.inspect(bind)

    columns = {
        column["name"]
        for column in inspector.get_columns("rooms")
    }

    if "water_meter_reading" not in columns:
        op.add_column(
            "rooms",
            sa.Column(
                "water_meter_reading",
                sa.Numeric(10, 2),
                nullable=False,
                server_default="0"
            )
        )

    # Refresh schema information after adding the first column.
    inspector = sa.inspect(bind)

    columns = {
        column["name"]
        for column in inspector.get_columns("rooms")
    }

    if "electricity_meter_reading" not in columns:
        op.add_column(
            "rooms",
            sa.Column(
                "electricity_meter_reading",
                sa.Numeric(10, 2),
                nullable=False,
                server_default="0"
            )
        )


def downgrade():
    # Preserve existing meter readings.
    raise RuntimeError(
        "Downgrade blocked to protect existing room meter readings."
    )
