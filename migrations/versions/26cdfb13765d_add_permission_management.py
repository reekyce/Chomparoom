
"""Add permission management

Revision ID: 26cdfb13765d
Revises: 7ca474aa1edb
Create Date: 2026-11-04 10:57:30.993080
"""

from alembic import op
import sqlalchemy as sa

revision = '26cdfb13765d'
down_revision = '7ca474aa1edb'
branch_labels = None
depends_on = None


def upgrade():
    op.create_table(
        'permissions',
        sa.Column('permission_id', sa.Integer(), nullable=False),
        sa.Column('permission_name', sa.String(100), nullable=False),
        sa.Column('description', sa.String(255), nullable=True),
        sa.PrimaryKeyConstraint('permission_id'),
        sa.UniqueConstraint('permission_name')
    )

    op.create_table(
        'user_permissions',
        sa.Column('user_permission_id', sa.Integer(), nullable=False),
        sa.Column('user_id', sa.Integer(), nullable=False),
        sa.Column('permission_id', sa.Integer(), nullable=False),
        sa.ForeignKeyConstraint(
            ['permission_id'],
            ['permissions.permission_id']
        ),
        sa.ForeignKeyConstraint(
            ['user_id'],
            ['users.user_id']
        ),
        sa.PrimaryKeyConstraint('user_permission_id'),
        sa.UniqueConstraint(
            'user_id',
            'permission_id',
            name='unique_user_permission'
        )
    )


def downgrade():
    op.drop_table('user_permissions')
    op.drop_table('permissions')
