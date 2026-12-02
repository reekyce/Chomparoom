
"""Add operator ownership to utility rates

Revision ID: f5be184426ac
Revises: 92b94d02e640
Create Date: 2026-12-02 12:21:24.211171
"""

from alembic import op
import sqlalchemy as sa


revision = "f5be184426ac"
down_revision = "92b94d02e640"
branch_labels = None
depends_on = None


def upgrade():

    with op.batch_alter_table(
        "utility_rates",
        schema=None
    ) as batch_op:

        # Preserve existing records with NULL operator_id.
        batch_op.add_column(
            sa.Column(
                "operator_id",
                sa.Integer(),
                nullable=True
            )
        )

        batch_op.create_index(
            "ix_utility_rates_operator_id",
            ["operator_id"],
            unique=False
        )

        batch_op.create_foreign_key(
            "fk_utility_rates_operator_id_users",
            "users",
            ["operator_id"],
            ["user_id"]
        )


def downgrade():

    with op.batch_alter_table(
        "utility_rates",
        schema=None
    ) as batch_op:

        batch_op.drop_constraint(
            "fk_utility_rates_operator_id_users",
            type_="foreignkey"
        )

        batch_op.drop_index(
            "ix_utility_rates_operator_id"
        )

        batch_op.drop_column("operator_id")
