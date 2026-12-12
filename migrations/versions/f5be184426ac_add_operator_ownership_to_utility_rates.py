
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
    bind = op.get_bind()
    inspector = sa.inspect(bind)

    columns = {
        column["name"]
        for column in inspector.get_columns("utility_rates")
    }

    if "operator_id" not in columns:
        op.add_column(
            "utility_rates",
            sa.Column(
                "operator_id",
                sa.Integer(),
                nullable=True
            )
        )

    inspector = sa.inspect(bind)

    indexes = {
        index["name"]
        for index in inspector.get_indexes("utility_rates")
    }

    if "ix_utility_rates_operator_id" not in indexes:
        op.create_index(
            "ix_utility_rates_operator_id",
            "utility_rates",
            ["operator_id"],
            unique=False
        )

    inspector = sa.inspect(bind)

    foreign_keys = {
        fk["name"]
        for fk in inspector.get_foreign_keys("utility_rates")
    }

    if "fk_utility_rates_operator_id_users" not in foreign_keys:
        op.create_foreign_key(
            "fk_utility_rates_operator_id_users",
            "utility_rates",
            "users",
            ["operator_id"],
            ["user_id"]
        )


def downgrade():
    bind = op.get_bind()
    inspector = sa.inspect(bind)

    foreign_keys = {
        fk["name"]
        for fk in inspector.get_foreign_keys("utility_rates")
    }

    if "fk_utility_rates_operator_id_users" in foreign_keys:
        op.drop_constraint(
            "fk_utility_rates_operator_id_users",
            "utility_rates",
            type_="foreignkey"
        )

    indexes = {
        index["name"]
        for index in inspector.get_indexes("utility_rates")
    }

    if "ix_utility_rates_operator_id" in indexes:
        op.drop_index(
            "ix_utility_rates_operator_id",
            table_name="utility_rates"
        )

    columns = {
        column["name"]
        for column in inspector.get_columns("utility_rates")
    }

    if "operator_id" in columns:
        op.drop_column("utility_rates", "operator_id")
