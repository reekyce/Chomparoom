
"""Create bookings table

Revision ID: e15f8a395c3f
Revises: 51b88feddd90
"""

from alembic import op
import sqlalchemy as sa

revision = "e15f8a395c3f"
down_revision = "51b88feddd90"
branch_labels = None
depends_on = None


def upgrade():
    bind = op.get_bind()
    inspector = sa.inspect(bind)

    if not inspector.has_table("bookings"):
        op.create_table(
            "bookings",
            sa.Column("booking_id", sa.Integer(), nullable=False),
            sa.Column("booking_code", sa.String(30), nullable=False),
            sa.Column("tenant_id", sa.Integer(), nullable=False),
            sa.Column("room_id", sa.Integer(), nullable=False),
            sa.Column("start_date", sa.Date(), nullable=False),
            sa.Column("end_date", sa.Date(), nullable=False),
            sa.Column("monthly_rent", sa.Numeric(10, 2), nullable=False),
            sa.Column("total_amount", sa.Numeric(10, 2), nullable=False),
            sa.Column("booking_status", sa.String(20), nullable=False),
            sa.Column("notes", sa.Text(), nullable=True),
            sa.Column("created_at", sa.DateTime(), nullable=False),
            sa.Column("updated_at", sa.DateTime(), nullable=False),

            sa.ForeignKeyConstraint(
                ["room_id"],
                ["rooms.room_id"],
                name="fk_bookings_room_id"
            ),
            sa.ForeignKeyConstraint(
                ["tenant_id"],
                ["tenants.tenant_id"],
                name="fk_bookings_tenant_id"
            ),

            sa.PrimaryKeyConstraint("booking_id"),
            sa.UniqueConstraint(
                "booking_code",
                name="uq_bookings_booking_code"
            )
        )


def downgrade():
    # Protect existing booking records.
    raise RuntimeError(
        "Downgrade blocked to protect existing booking records."
    )
