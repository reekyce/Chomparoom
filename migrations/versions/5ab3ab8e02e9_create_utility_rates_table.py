
"""Create utility rates table

Revision ID: 5ab3ab8e02e9
Revises: e15f8a395c3f
"""

from alembic import op
import sqlalchemy as sa


revision = "5ab3ab8e02e9"
down_revision = "e15f8a395c3f"
branch_labels = None
depends_on = None


def upgrade():
    inspector = sa.inspect(op.get_bind())

    if not inspector.has_table("utility_rates"):
        op.create_table(
            "utility_rates",
            sa.Column(
                "rate_id",
                sa.Integer(),
                nullable=False
            ),
            sa.Column(
                "utility_type",
                sa.String(length=30),
                nullable=False
            ),
            sa.Column(
                "unit",
                sa.String(length=20),
                nullable=False
            ),
            sa.Column(
                "price_per_unit",
                sa.Numeric(precision=10, scale=2),
                nullable=False
            ),
            sa.Column(
                "effective_from",
                sa.Date(),
                nullable=False
            ),
            sa.Column(
                "created_at",
                sa.DateTime(),
                nullable=False
            ),
            sa.PrimaryKeyConstraint(
                "rate_id",
                name="pk_utility_rates"
            )
        )


def downgrade():
    raise RuntimeError(
        "Downgrade blocked to protect existing utility rate records."
    )
