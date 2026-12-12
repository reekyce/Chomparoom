
"""Add operator payment billing method

Revision ID: 92b94d02e640
Revises: c36bbb7fd9bd
Create Date: 2026-12-02 09:32:44.937482
"""

from alembic import op
import sqlalchemy as sa

revision = "92b94d02e640"
down_revision = "c36bbb7fd9bd"
branch_labels = None
depends_on = None


def upgrade():
    inspector = sa.inspect(op.get_bind())

    columns = {
        column["name"]
        for column in inspector.get_columns("payments")
    }

    if "billing_method" not in columns:
        op.add_column(
            "payments",
            sa.Column(
                "billing_method",
                sa.String(length=30),
                nullable=False,
                server_default=sa.text("'move_in_date'")
            )
        )


def downgrade():
    inspector = sa.inspect(op.get_bind())

    columns = {
        column["name"]
        for column in inspector.get_columns("payments")
    }

    if "billing_method" in columns:
        op.drop_column("payments", "billing_method")
