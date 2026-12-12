
"""Allow nullable booking end date

Revision ID: 746d8e130248
Revises: ada7aca034a9
"""

from alembic import op
import sqlalchemy as sa


revision = "746d8e130248"
down_revision = "ada7aca034a9"
branch_labels = None
depends_on = None


def upgrade():
    inspector = sa.inspect(op.get_bind())

    columns = {
        column["name"]: column
        for column in inspector.get_columns("bookings")
    }

    if "end_date" not in columns:
        raise RuntimeError(
            "bookings.end_date does not exist."
        )

    if not columns["end_date"]["nullable"]:
        op.alter_column(
            "bookings",
            "end_date",
            existing_type=sa.Date(),
            nullable=True
        )


def downgrade():
    bind = op.get_bind()

    result = bind.execute(
        sa.text(
            "SELECT COUNT(*) FROM bookings WHERE end_date IS NULL"
        )
    ).scalar()

    if result:
        raise RuntimeError(
            "Cannot make bookings.end_date NOT NULL because "
            f"{result} booking record(s) have NULL end_date."
        )

    op.alter_column(
        "bookings",
        "end_date",
        existing_type=sa.Date(),
        nullable=False
    )
