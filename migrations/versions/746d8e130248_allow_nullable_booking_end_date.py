
"""Allow nullable booking end date

Revision ID: 746d8e130248
Revises: ada7aca034a9
Create Date: 2026-11-11 10:51:54.596976
"""

from alembic import op
import sqlalchemy as sa


revision = '746d8e130248'
down_revision = 'ada7aca034a9'
branch_labels = None
depends_on = None


def upgrade():
    with op.batch_alter_table('bookings', schema=None) as batch_op:
        batch_op.alter_column(
            'end_date',
            existing_type=sa.DATE(),
            nullable=True
        )


def downgrade():
    with op.batch_alter_table('bookings', schema=None) as batch_op:
        batch_op.alter_column(
            'end_date',
            existing_type=sa.DATE(),
            nullable=False
        )
