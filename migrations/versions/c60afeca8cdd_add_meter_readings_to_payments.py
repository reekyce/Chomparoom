
"""Add meter readings to payments

Revision ID: c60afeca8cdd
Revises: 295a0a04a48b
Create Date: 2026-11-04 16:14:07.260040
"""

from alembic import op
import sqlalchemy as sa

revision = 'c60afeca8cdd'
down_revision = '295a0a04a48b'
branch_labels = None
depends_on = None


def upgrade():
    inspector = sa.inspect(op.get_bind())

    columns = {
        column["name"]
        for column in inspector.get_columns("payments")
    }

    new_columns = [
        sa.Column(
            "water_previous",
            sa.Numeric(10, 3),
            nullable=False,
            server_default=sa.text("0.000")
        ),
        sa.Column(
            "water_current",
            sa.Numeric(10, 3),
            nullable=False,
            server_default=sa.text("0.000")
        ),
        sa.Column(
            "electricity_previous",
            sa.Numeric(10, 2),
            nullable=False,
            server_default=sa.text("0.00")
        ),
        sa.Column(
            "electricity_current",
            sa.Numeric(10, 2),
            nullable=False,
            server_default=sa.text("0.00")
        )
    ]

    for column in new_columns:
        if column.name not in columns:
            op.add_column("payments", column)


def downgrade():
    inspector = sa.inspect(op.get_bind())

    columns = {
        column["name"]
        for column in inspector.get_columns("payments")
    }

    for column_name in [
        "electricity_current",
        "electricity_previous",
        "water_current",
        "water_previous"
    ]:
        if column_name in columns:
            op.drop_column("payments", column_name)
