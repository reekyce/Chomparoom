
"""Add ID card number to tenants

Revision ID: 51b88feddd90
Revises: bb9f22d61ce4
"""

from alembic import op
import sqlalchemy as sa

revision = "51b88feddd90"
down_revision = "bb9f22d61ce4"
branch_labels = None
depends_on = None


def upgrade():
    # Add the new field without deleting existing tenant data.
    op.add_column(
        "tenants",
        sa.Column("id_card_number", sa.String(150), nullable=True)
    )


def downgrade():
    op.drop_column("tenants", "id_card_number")
