
"""Add meter readings to payments

Revision ID: c60afeca8cdd
Revises: 295a0a04a48b
Create Date: 2026-11-04 16:14:07.260040
"""

from alembic import op
import sqlalchemy as sa


# Revision identifiers
revision = 'c60afeca8cdd'
down_revision = '295a0a04a48b'
branch_labels = None
depends_on = None


def upgrade():
    with op.batch_alter_table('payments', schema=None) as batch_op:
        batch_op.add_column(
            sa.Column(
                'water_previous',
                sa.Numeric(precision=10, scale=3),
                nullable=False,
                server_default='0.000'
            )
        )

        batch_op.add_column(
            sa.Column(
                'water_current',
                sa.Numeric(precision=10, scale=3),
                nullable=False,
                server_default='0.000'
            )
        )

        batch_op.add_column(
            sa.Column(
                'electricity_previous',
                sa.Numeric(precision=10, scale=2),
                nullable=False,
                server_default='0.00'
            )
        )

        batch_op.add_column(
            sa.Column(
                'electricity_current',
                sa.Numeric(precision=10, scale=2),
                nullable=False,
                server_default='0.00'
            )
        )


def downgrade():
    with op.batch_alter_table('payments', schema=None) as batch_op:
        batch_op.drop_column('electricity_current')
        batch_op.drop_column('electricity_previous')
        batch_op.drop_column('water_current')
        batch_op.drop_column('water_previous')
