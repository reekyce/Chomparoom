
"""Add user contact and login information

Revision ID: c36bbb7fd9bd
Revises: 23bedf96f072
Create Date: 2026-12-02 08:14:33.344053
"""

from alembic import op
import sqlalchemy as sa
from sqlalchemy import inspect


revision = 'c36bbb7fd9bd'
down_revision = '23bedf96f072'
branch_labels = None
depends_on = None


def upgrade():
    bind = op.get_bind()
    inspector = inspect(bind)

    # --------------------------------------------------
    # 1. Update invoice_templates unique constraint
    # --------------------------------------------------
    if inspector.has_table('invoice_templates'):

        unique_constraints = {
            item['name']
            for item in inspector.get_unique_constraints(
                'invoice_templates'
            )
        }

        # Remove the old constraint on operator_id + template_name.
        if 'uq_invoice_template_operator_name' in unique_constraints:
            op.drop_constraint(
                'uq_invoice_template_operator_name',
                'invoice_templates',
                type_='unique'
            )

        # Refresh database inspection.
        inspector = inspect(bind)

        unique_constraints = {
            item['name']
            for item in inspector.get_unique_constraints(
                'invoice_templates'
            )
        }

        # Each operator can have one invoice template.
        if 'uq_invoice_template_operator' not in unique_constraints:
            op.create_unique_constraint(
                'uq_invoice_template_operator',
                'invoice_templates',
                ['operator_id']
            )

    # --------------------------------------------------
    # 2. Add user contact and login columns
    # --------------------------------------------------
    inspector = inspect(bind)

    if inspector.has_table('users'):

        user_columns = {
            column['name']
            for column in inspector.get_columns('users')
        }

        if 'phone_number' not in user_columns:
            op.add_column(
                'users',
                sa.Column(
                    'phone_number',
                    sa.String(length=20),
                    nullable=True
                )
            )

        if 'telegram_username' not in user_columns:
            op.add_column(
                'users',
                sa.Column(
                    'telegram_username',
                    sa.String(length=50),
                    nullable=True
                )
            )

        if 'updated_at' not in user_columns:
            op.add_column(
                'users',
                sa.Column(
                    'updated_at',
                    sa.DateTime(),
                    nullable=True
                )
            )

        if 'last_login_at' not in user_columns:
            op.add_column(
                'users',
                sa.Column(
                    'last_login_at',
                    sa.DateTime(),
                    nullable=True
                )
            )


def downgrade():
    bind = op.get_bind()
    inspector = inspect(bind)

    # --------------------------------------------------
    # 1. Restore invoice_templates unique constraint
    # --------------------------------------------------
    if inspector.has_table('invoice_templates'):

        unique_constraints = {
            item['name']
            for item in inspector.get_unique_constraints(
                'invoice_templates'
            )
        }

        if 'uq_invoice_template_operator' in unique_constraints:
            op.drop_constraint(
                'uq_invoice_template_operator',
                'invoice_templates',
                type_='unique'
            )

        inspector = inspect(bind)

        unique_constraints = {
            item['name']
            for item in inspector.get_unique_constraints(
                'invoice_templates'
            )
        }

        if 'uq_invoice_template_operator_name' not in unique_constraints:
            op.create_unique_constraint(
                'uq_invoice_template_operator_name',
                'invoice_templates',
                ['operator_id', 'template_name']
            )

    # --------------------------------------------------
    # 2. Remove user contact and login columns
    # --------------------------------------------------
    inspector = inspect(bind)

    if inspector.has_table('users'):

        user_columns = {
            column['name']
            for column in inspector.get_columns('users')
        }

        for column_name in [
            'last_login_at',
            'updated_at',
            'telegram_username',
            'phone_number'
        ]:
            if column_name in user_columns:
                op.drop_column('users', column_name)
