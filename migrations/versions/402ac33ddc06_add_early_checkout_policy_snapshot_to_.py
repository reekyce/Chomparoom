
"""Add early checkout policy snapshot to payments

Revision ID: 402ac33ddc06
Revises: 68bc2ed14333
Create Date: 2026-12-04 10:21:52.989612
"""

from alembic import op
import sqlalchemy as sa

revision = '402ac33ddc06'
down_revision = '68bc2ed14333'
branch_labels = None
depends_on = None


def upgrade():
    inspector = sa.inspect(op.get_bind())

    columns = {
        column["name"]
        for column in inspector.get_columns("payments")
    }

    if "early_checkout_billing_policy" not in columns:
        op.add_column(
            "payments",
            sa.Column(
                "early_checkout_billing_policy",
                sa.String(length=30),
                nullable=True
            )
        )


def downgrade():
    inspector = sa.inspect(op.get_bind())

    columns = {
        column["name"]
        for column in inspector.get_columns("payments")
    }

    if "early_checkout_billing_policy" in columns:
        op.drop_column(
            "payments",
            "early_checkout_billing_policy"
        )
