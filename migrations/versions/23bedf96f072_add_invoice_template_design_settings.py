
"""Add invoice template design settings

Revision ID: 23bedf96f072
Revises: 882667adacdb
Create Date: 2026-12-01 13:53:01.905128
"""

from alembic import op
import sqlalchemy as sa


revision = '23bedf96f072'
down_revision = '882667adacdb'
branch_labels = None
depends_on = None


def upgrade():
    with op.batch_alter_table('invoice_templates', schema=None) as batch_op:
        batch_op.add_column(
            sa.Column(
                'design_key',
                sa.String(length=30),
                nullable=False,
                server_default='modern'
            )
        )

        batch_op.add_column(
            sa.Column(
                'customization_data',
                sa.JSON(),
                nullable=False,
                server_default=sa.text("'{}'::json")
            )
        )


def downgrade():
    with op.batch_alter_table('invoice_templates', schema=None) as batch_op:
        batch_op.drop_column('customization_data')
        batch_op.drop_column('design_key')
