
"""Make room number unique per operator

Revision ID: c314eb8626ab
Revises: a44606043516
"""

from alembic import op

revision = "c314eb8626ab"
down_revision = "a44606043516"
branch_labels = None
depends_on = None


def upgrade():
    # Remove the old global unique index in MySQL.
    op.drop_index("room_number", table_name="rooms")

    # Room numbers must be unique only within each operator.
    op.create_unique_constraint(
        "uq_room_creator_room_number",
        "rooms",
        ["created_by", "room_number"]
    )


def downgrade():
    op.drop_constraint(
        "uq_room_creator_room_number",
        "rooms",
        type_="unique"
    )

    # Restore the original global unique constraint.
    op.create_unique_constraint(
        "room_number",
        "rooms",
        ["room_number"]
    )
