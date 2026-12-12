
"""Create rooms table

Revision ID: 55ccba766f52
Revises: 26cdfb13765d
Create Date: 2026-11-04 12:33:14.388803
"""

from alembic import op
import sqlalchemy as sa

revision = '55ccba766f52'
down_revision = '26cdfb13765d'
branch_labels = None
depends_on = None


def upgrade():
    inspector = sa.inspect(op.get_bind())

    if not inspector.has_table('rooms'):
        op.create_table(
            'rooms',
            sa.Column('room_id', sa.Integer(), nullable=False),
            sa.Column('room_number', sa.String(30), nullable=False),
            sa.Column('floor', sa.Integer(), nullable=False),
            sa.Column('room_name', sa.String(100), nullable=False),
            sa.Column(
                'monthly_rent',
                sa.Numeric(10, 2),
                nullable=False
            ),
            sa.Column('capacity', sa.Integer(), nullable=False),
            sa.Column('description', sa.Text(), nullable=True),
            sa.Column('status', sa.String(30), nullable=False),
            sa.Column('created_at', sa.DateTime(), nullable=False),
            sa.Column('updated_at', sa.DateTime(), nullable=False),
            sa.PrimaryKeyConstraint('room_id'),
            sa.UniqueConstraint('room_number')
        )


def downgrade():
    inspector = sa.inspect(op.get_bind())

    if inspector.has_table('rooms'):
        op.drop_table('rooms')
