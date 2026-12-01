
"""Add operator ownership to utility rates

Revision ID: f76531a61a0c
Revises: cd0f3b79afc2
"""

from alembic import op
import sqlalchemy as sa


revision = "f76531a61a0c"
down_revision = "cd0f3b79afc2"
branch_labels = None
depends_on = None


def upgrade():

    # 1. Add operator_id index and foreign key to payment_transactions.
    # Keep the existing unique constraint on (created_by, payment_code).
    op.create_index(
        "ix_payment_transactions_operator_id",
        "payment_transactions",
        ["operator_id"],
        unique=False
    )

    op.create_foreign_key(
        "fk_payment_transactions_operator_id_users",
        "payment_transactions",
        "users",
        ["operator_id"],
        ["user_id"]
    )

    # 2. Add created_by as nullable first.
    op.add_column(
        "utility_rates",
        sa.Column("created_by", sa.Integer(), nullable=True)
    )

    # 3. Assign existing utility rates to Admin (user_id=1).
    op.execute(
        "UPDATE utility_rates SET created_by = 1 WHERE created_by IS NULL"
    )

    # 4. Make created_by mandatory.
    op.alter_column(
        "utility_rates",
        "created_by",
        existing_type=sa.Integer(),
        nullable=False
    )

    # 5. Add index and foreign key.
    op.create_index(
        "ix_utility_rates_created_by",
        "utility_rates",
        ["created_by"],
        unique=False
    )

    op.create_foreign_key(
        "fk_utility_rates_created_by_users",
        "utility_rates",
        "users",
        ["created_by"],
        ["user_id"]
    )


def downgrade():

    op.drop_constraint(
        "fk_utility_rates_created_by_users",
        "utility_rates",
        type_="foreignkey"
    )

    op.drop_index(
        "ix_utility_rates_created_by",
        table_name="utility_rates"
    )

    op.drop_column("utility_rates", "created_by")

    op.drop_constraint(
        "fk_payment_transactions_operator_id_users",
        "payment_transactions",
        type_="foreignkey"
    )

    op.drop_index(
        "ix_payment_transactions_operator_id",
        table_name="payment_transactions"
    )
