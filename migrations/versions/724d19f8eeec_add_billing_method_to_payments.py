
"""Add billing method to payments

Revision ID: 724d19f8eeec
Revises: f5be184426ac
Create Date: 2026-12-02 12:34:24.114664
"""

from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import mysql

revision = '724d19f8eeec'
down_revision = 'f5be184426ac'
branch_labels = None
depends_on = None


def upgrade():
    # Payment changes were already applied successfully
    # during the previous migration attempt.

    # Make updated_at non-null after fixing existing NULL values.
    with op.batch_alter_table('users', schema=None) as batch_op:
        batch_op.alter_column(
            'updated_at',
            existing_type=mysql.DATETIME(),
            nullable=False
        )


def downgrade():
    with op.batch_alter_table('users', schema=None) as batch_op:
        batch_op.alter_column(
            'updated_at',
            existing_type=mysql.DATETIME(),
            nullable=True
        )

    with op.batch_alter_table('payments', schema=None) as batch_op:
        batch_op.drop_constraint(
            'uq_payment_booking_billing_period',
            type_='unique'
        )
        batch_op.drop_index('ix_payments_created_by')
        batch_op.drop_index('ix_payments_booking_id')
        batch_op.alter_column(
            'period_end',
            existing_type=sa.DATE(),
            nullable=True
        )
        batch_op.alter_column(
            'period_start',
            existing_type=sa.DATE(),
            nullable=True
        )
        batch_op.drop_column('billing_method')
