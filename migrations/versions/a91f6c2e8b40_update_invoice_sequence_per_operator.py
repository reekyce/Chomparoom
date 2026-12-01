
"""Update invoice sequence to yearly per Operator.

Revision ID: a91f6c2e8b40
Revises: 263730558097
"""

from alembic import op
import sqlalchemy as sa


revision = "a91f6c2e8b40"
down_revision = "263730558097"
branch_labels = None
depends_on = None


def upgrade():
    # Remove the old global yearly unique constraint.
    op.drop_constraint(
        "year",
        "invoice_sequences",
        type_="unique"
    )

    # Add the Operator owner.
    # Existing table is empty, so this is safe.
    op.add_column(
        "invoice_sequences",
        sa.Column(
            "operator_id",
            sa.Integer(),
            nullable=False
        )
    )

    # Add the Operator foreign key.
    op.create_foreign_key(
        "fk_invoice_sequences_operator_id_users",
        "invoice_sequences",
        "users",
        ["operator_id"],
        ["user_id"]
    )

    # Add an index for Operator lookups.
    op.create_index(
        "ix_invoice_sequences_operator_id",
        "invoice_sequences",
        ["operator_id"],
        unique=False
    )

    # Each Operator has one sequence per year.
    op.create_unique_constraint(
        "uq_invoice_sequence_operator_year",
        "invoice_sequences",
        ["operator_id", "year"]
    )


def downgrade():
    connection = op.get_bind()

    duplicate_year = connection.execute(
        sa.text("""
            SELECT year
            FROM invoice_sequences
            GROUP BY year
            HAVING COUNT(*) > 1
            LIMIT 1
        """)
    ).first()

    if duplicate_year:
        raise RuntimeError(
            "Cannot downgrade: multiple Operators have "
            "invoice sequences for the same year."
        )

    op.drop_constraint(
        "uq_invoice_sequence_operator_year",
        "invoice_sequences",
        type_="unique"
    )

    op.drop_index(
        "ix_invoice_sequences_operator_id",
        table_name="invoice_sequences"
    )

    op.drop_constraint(
        "fk_invoice_sequences_operator_id_users",
        "invoice_sequences",
        type_="foreignkey"
    )

    op.drop_column(
        "invoice_sequences",
        "operator_id"
    )

    op.create_unique_constraint(
        "year",
        "invoice_sequences",
        ["year"]
    )
