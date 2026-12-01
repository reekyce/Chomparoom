
"""Add individual invoice completion

Revision ID: ada7aca034a9
Revises: 331561b332ee
"""

from alembic import op
import sqlalchemy as sa


revision = "ada7aca034a9"
down_revision = "331561b332ee"
branch_labels = None
depends_on = None


def upgrade():
    # Add invoice status
    op.add_column(
        "payments",
        sa.Column(
            "invoice_status",
            sa.String(length=20),
            nullable=False,
            server_default="Draft"
        )
    )

    # Add individual completion status
    op.add_column(
        "payments",
        sa.Column(
            "is_completed",
            sa.Boolean(),
            nullable=False,
            server_default=sa.false()
        )
    )

    op.create_index(
        "ix_payments_is_completed",
        "payments",
        ["is_completed"],
        unique=False
    )


def downgrade():
    op.drop_index(
        "ix_payments_is_completed",
        table_name="payments"
    )

    op.drop_column("payments", "is_completed")
    op.drop_column("payments", "invoice_status")