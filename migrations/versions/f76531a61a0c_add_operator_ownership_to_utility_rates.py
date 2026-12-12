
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

    # 1. Add created_by to utility_rates.
    op.add_column(
        "utility_rates",
        sa.Column("created_by", sa.Integer(), nullable=True)
    )

    # 2. Assign existing utility rates to Admin (user_id=1).
    op.execute(
        "UPDATE utility_rates SET created_by = 1 WHERE created_by IS NULL"
    )

    # 3. Make created_by mandatory.
    op.alter_column(
        "utility_rates",
        "created_by",
        existing_type=sa.Integer(),
        nullable=False
    )

    # 4. Add index.
    op.create_index(
        "ix_utility_rates_created_by",
        "utility_rates",
        ["created_by"],
        unique=False
    )

    # 5. Add foreign key to users.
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
