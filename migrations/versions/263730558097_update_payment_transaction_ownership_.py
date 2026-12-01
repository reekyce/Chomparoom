
"""Update payment transaction ownership constraint

Revision ID: 263730558097
Revises: f76531a61a0c
"""

from alembic import op

revision = "263730558097"
down_revision = "f76531a61a0c"
branch_labels = None
depends_on = None


def upgrade():

    # Step 1: Create a separate index for created_by.
    # This keeps the existing created_by foreign key supported.
    op.create_index(
        "ix_payment_transactions_created_by",
        "payment_transactions",
        ["created_by"],
        unique=False
    )

    # Step 2: Drop the old unique constraint.
    # Old constraint: (created_by, payment_code)
    op.drop_constraint(
        "uq_payment_transaction_operator_code",
        "payment_transactions",
        type_="unique"
    )

    # Step 3: Create the new unique constraint.
    # New constraint: (operator_id, payment_code)
    op.create_unique_constraint(
        "uq_payment_transaction_operator_code",
        "payment_transactions",
        ["operator_id", "payment_code"]
    )


def downgrade():

    # Step 1: Drop the new unique constraint.
    op.drop_constraint(
        "uq_payment_transaction_operator_code",
        "payment_transactions",
        type_="unique"
    )

    # Step 2: Restore the old unique constraint.
    op.create_unique_constraint(
        "uq_payment_transaction_operator_code",
        "payment_transactions",
        ["created_by", "payment_code"]
    )

    # Step 3: Remove the additional created_by index.
    op.drop_index(
        "ix_payment_transactions_created_by",
        table_name="payment_transactions"
    )
