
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
    inspector = sa.inspect(op.get_bind())

    columns = {
        column["name"]
        for column in inspector.get_columns("tenants")
    }

    if "id_card_number" not in columns:
        op.add_column(
            "tenants",
            sa.Column(
                "id_card_number",
                sa.String(length=150),
                nullable=True
            )
        )


def downgrade():
    inspector = sa.inspect(op.get_bind())

    columns = {
        column["name"]
        for column in inspector.get_columns("tenants")
    }

    if "id_card_number" in columns:
        op.drop_column("tenants", "id_card_number")
