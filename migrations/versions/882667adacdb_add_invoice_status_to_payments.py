
"""Add invoice status to payments

Revision ID: 882667adacdb
Revises: a91f6c2e8b40
Create Date: 2026-12-01 13:08:21.988466
"""

from alembic import op
import sqlalchemy as sa
from sqlalchemy import inspect


revision = '882667adacdb'
down_revision = 'a91f6c2e8b40'
branch_labels = None
depends_on = None


def upgrade():
    bind = op.get_bind()
    inspector = inspect(bind)

    # --------------------------------------------------
    # 1. Create invoice_templates if it does not exist
    # --------------------------------------------------
    if not inspector.has_table('invoice_templates'):

        op.create_table(
            'invoice_templates',

            sa.Column('template_id', sa.Integer(), nullable=False),
            sa.Column('operator_id', sa.Integer(), nullable=False),
            sa.Column('template_name', sa.String(100), nullable=False),
            sa.Column('business_name', sa.String(150), nullable=True),
            sa.Column('business_address', sa.Text(), nullable=True),
            sa.Column('business_phone', sa.String(30), nullable=True),
            sa.Column('business_email', sa.String(120), nullable=True),
            sa.Column('logo_path', sa.String(255), nullable=True),

            sa.Column(
                'primary_color',
                sa.String(20),
                server_default='#800000',
                nullable=False
            ),

            sa.Column(
                'language',
                sa.String(10),
                server_default='en',
                nullable=False
            ),

            sa.Column(
                'is_default',
                sa.Boolean(),
                server_default=sa.false(),
                nullable=False
            ),

            sa.Column('created_at', sa.DateTime(), nullable=False),
            sa.Column('updated_at', sa.DateTime(), nullable=False),

            sa.ForeignKeyConstraint(
                ['operator_id'],
                ['users.user_id']
            ),

            sa.PrimaryKeyConstraint('template_id'),

            sa.UniqueConstraint(
                'operator_id',
                'template_name',
                name='uq_invoice_template_operator_name'
            )
        )

    inspector = inspect(bind)

    # Invoice template indexes
    if inspector.has_table('invoice_templates'):
        indexes = {
            index['name']
            for index in inspector.get_indexes('invoice_templates')
        }

        if 'ix_invoice_templates_is_default' not in indexes:
            op.create_index(
                'ix_invoice_templates_is_default',
                'invoice_templates',
                ['is_default'],
                unique=False
            )

        if 'ix_invoice_templates_operator_id' not in indexes:
            op.create_index(
                'ix_invoice_templates_operator_id',
                'invoice_templates',
                ['operator_id'],
                unique=False
            )

    # --------------------------------------------------
    # 2. Create invoice_snapshots if it does not exist
    # --------------------------------------------------
    inspector = inspect(bind)

    if not inspector.has_table('invoice_snapshots'):

        op.create_table(
            'invoice_snapshots',

            sa.Column('snapshot_id', sa.Integer(), nullable=False),
            sa.Column('payment_id', sa.Integer(), nullable=False),
            sa.Column('operator_id', sa.Integer(), nullable=False),
            sa.Column('template_id', sa.Integer(), nullable=True),
            sa.Column('invoice_data', sa.JSON(), nullable=False),
            sa.Column('template_data', sa.JSON(), nullable=False),
            sa.Column('issued_at', sa.DateTime(), nullable=False),

            sa.ForeignKeyConstraint(
                ['operator_id'],
                ['users.user_id']
            ),

            sa.ForeignKeyConstraint(
                ['payment_id'],
                ['payments.payment_id']
            ),

            sa.ForeignKeyConstraint(
                ['template_id'],
                ['invoice_templates.template_id'],
                ondelete='SET NULL'
            ),

            sa.PrimaryKeyConstraint('snapshot_id')
        )

    # Invoice snapshot indexes
    inspector = inspect(bind)

    if inspector.has_table('invoice_snapshots'):
        indexes = {
            index['name']
            for index in inspector.get_indexes('invoice_snapshots')
        }

        if 'ix_invoice_snapshots_issued_at' not in indexes:
            op.create_index(
                'ix_invoice_snapshots_issued_at',
                'invoice_snapshots',
                ['issued_at'],
                unique=False
            )

        if 'ix_invoice_snapshots_operator_id' not in indexes:
            op.create_index(
                'ix_invoice_snapshots_operator_id',
                'invoice_snapshots',
                ['operator_id'],
                unique=False
            )

        if 'ix_invoice_snapshots_payment_id' not in indexes:
            op.create_index(
                'ix_invoice_snapshots_payment_id',
                'invoice_snapshots',
                ['payment_id'],
                unique=True
            )

    # --------------------------------------------------
    # 3. Add missing columns to payments
    # --------------------------------------------------
    inspector = inspect(bind)

    if inspector.has_table('payments'):
        columns = {
            column['name']
            for column in inspector.get_columns('payments')
        }

        if 'invoice_status' not in columns:
            op.add_column(
                'payments',
                sa.Column(
                    'invoice_status',
                    sa.String(20),
                    server_default='Draft',
                    nullable=False
                )
            )

        if 'issued_at' not in columns:
            op.add_column(
                'payments',
                sa.Column(
                    'issued_at',
                    sa.DateTime(),
                    nullable=True
                )
            )

    # --------------------------------------------------
    # 4. Create payment invoice status index
    # --------------------------------------------------
    inspector = inspect(bind)

    if inspector.has_table('payments'):
        indexes = {
            index['name']
            for index in inspector.get_indexes('payments')
        }

        if 'ix_payments_invoice_status' not in indexes:
            columns = {
                column['name']
                for column in inspector.get_columns('payments')
            }

            if 'invoice_status' in columns:
                op.create_index(
                    'ix_payments_invoice_status',
                    'payments',
                    ['invoice_status'],
                    unique=False
                )


def downgrade():
    # This migration may preserve objects that existed before
    # the migration. Avoid deleting potentially existing data.
    raise RuntimeError(
        "Automatic downgrade is disabled for this migration. "
        "Review existing database objects before reverting."
    )
