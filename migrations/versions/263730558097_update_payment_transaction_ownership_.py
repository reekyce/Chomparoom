
"""Update payment transaction ownership constraint

Revision ID: 263730558097
Revises: f76531a61a0c
"""

from alembic import op
import sqlalchemy as sa


revision = "263730558097"
down_revision = "f76531a61a0c"
branch_labels = None
depends_on = None


def upgrade():

    # 1. Add operator_id to payment_transactions.
    op.add_column(
        "payment_transactions",
        sa.Column("operator_id", sa.Integer(), nullable=True)
    )

    # 2. Copy the invoice owner's ID into each transaction.
    op.execute("""
        UPDATE payment_transactions AS pt
        SET operator_id = p.created_by
        FROM payments AS p
        WHERE pt.payment_id = p.payment_id
          AND pt.operator_id IS NULL
    """)

    # 3. Add operator_id index.
    op.create_index(
        "ix_payment_transactions_operator_id",
        "payment_transactions",
        ["operator_id"],
        unique=False
    )

    # 4. Add operator foreign key.
    op.create_foreign_key(
        "fk_payment_transactions_operator_id_users",
        "payment_transactions",
        "users",
        ["operator_id"],
        ["user_id"]
    )

    # 5. Add created_by index.
    op.create_index(
        "ix_payment_transactions_created_by",
        "payment_transactions",
        ["created_by"],
        unique=False
    )

    # 6. Remove the old unique constraint.
    op.drop_constraint(
        "uq_payment_transaction_operator_code",
        "payment_transactions",
        type_="unique"
    )

    # 7. Create the new unique constraint.
    op.create_unique_constraint(
        "uq_payment_transaction_operator_code",
        "payment_transactions",
        ["operator_id", "payment_code"]
    )


def downgrade():

    op.drop_constraint(
        "uq_payment_transaction_operator_code",
        "payment_transactions",
        type_="unique"
    )

    op.drop_constraint(
        "fk_payment_transactions_operator_id_users",
        "payment_transactions",
        type_="foreignkey"
    )

    op.drop_index(
        "ix_payment_transactions_operator_id",
        table_name="payment_transactions"
    )

    op.drop_column(
        "payment_transactions",
        "operator_id"
    )

    op.create_unique_constraint(
        "uq_payment_transaction_operator_code",
        "payment_transactions",
        ["created_by", "payment_code"]
    )

    op.drop_index(
        "ix_payment_transactions_created_by",
        table_name="payment_transactions"
    )
