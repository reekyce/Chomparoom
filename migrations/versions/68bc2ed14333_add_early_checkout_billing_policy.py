
"""Add early checkout billing policy

Revision ID: 68bc2ed14333
Revises: 724d19f8eeec
Create Date: 2026-12-04 09:53:33.395357
"""

from alembic import op
import sqlalchemy as sa

revision = '68bc2ed14333'
down_revision = '724d19f8eeec'
branch_labels = None
depends_on = None


def upgrade():
    inspector = sa.inspect(op.get_bind())

    columns = {
        column["name"]
        for column in inspector.get_columns("users")
    }

    if "early_checkout_billing_policy" not in columns:
        op.add_column(
            "users",
            sa.Column(
                "early_checkout_billing_policy",
                sa.String(length=30),
                nullable=False,
                server_default=sa.text("'daily_prorated'")
            )
        )


def downgrade():
    inspector = sa.inspect(op.get_bind())

    columns = {
        column["name"]
        for column in inspector.get_columns("users")
    }

    if "early_checkout_billing_policy" in columns:
        op.drop_column(
            "users",
            "early_checkout_billing_policy"
        )
