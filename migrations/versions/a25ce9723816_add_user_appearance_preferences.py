
"""Add user appearance preferences

Revision ID: a25ce9723816
Revises: da36d05e0993
"""

from alembic import op
import sqlalchemy as sa


revision = "a25ce9723816"
down_revision = "da36d05e0993"
branch_labels = None
depends_on = None


def upgrade():
    bind = op.get_bind()
    inspector = sa.inspect(bind)

    if not inspector.has_table("user_preferences"):
        op.create_table(
            "user_preferences",
            sa.Column(
                "id",
                sa.Integer(),
                nullable=False
            ),
            sa.Column(
                "user_id",
                sa.Integer(),
                nullable=False
            ),
            sa.Column(
                "font_size",
                sa.String(length=20),
                server_default="medium",
                nullable=False
            ),
            sa.Column(
                "updated_at",
                sa.DateTime(),
                nullable=False
            ),
            sa.ForeignKeyConstraint(
                ["user_id"],
                ["users.user_id"],
                name="fk_user_preferences_user_id",
                ondelete="CASCADE"
            ),
            sa.PrimaryKeyConstraint("id")
        )

    inspector = sa.inspect(bind)

    indexes = {
        index["name"]
        for index in inspector.get_indexes("user_preferences")
    }

    if "uq_user_preferences_user_id" not in indexes:
        op.create_index(
            "uq_user_preferences_user_id",
            "user_preferences",
            ["user_id"],
            unique=True
        )


def downgrade():
    raise RuntimeError(
        "Downgrade blocked to preserve user appearance preferences."
    )
