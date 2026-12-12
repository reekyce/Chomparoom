
"""Create invoice sequence table

Revision ID: 295a0a04a48b
Revises: ee2e4ab12839
"""

from alembic import op
import sqlalchemy as sa


revision = "295a0a04a48b"
down_revision = "ee2e4ab12839"
branch_labels = None
depends_on = None


def upgrade():
    op.create_table(
        "invoice_sequences",

        sa.Column(
            "sequence_id",
            sa.Integer(),
            primary_key=True
        ),

        sa.Column(
            "year",
            sa.Integer(),
            nullable=False
        ),

        sa.Column(
            "last_number",
            sa.Integer(),
            nullable=False,
            server_default=sa.text("0")
        ),

        sa.UniqueConstraint(
            "year",
            name="uq_invoice_sequences_year"
        )
    )


def downgrade():
    op.drop_table("invoice_sequences")
