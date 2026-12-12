
"""Make room number unique per operator

Revision ID: c314eb8626ab
Revises: a44606043516
"""

from alembic import op
import sqlalchemy as sa

revision = "c314eb8626ab"
down_revision = "a44606043516"
branch_labels = None
depends_on = None


def upgrade():
    bind = op.get_bind()
    inspector = sa.inspect(bind)

    # Find existing indexes and unique constraints.
    indexes = inspector.get_indexes("rooms")
    constraints = inspector.get_unique_constraints("rooms")

    # Remove the old global unique index if it exists.
    for index in indexes:
        if (
            index["name"] == "room_number"
            and index.get("unique", False)
        ):
            op.drop_index("room_number", table_name="rooms")
            break

    # Remove the old global unique constraint if it exists.
    for constraint in constraints:
        if (
            constraint["name"] == "room_number"
            and constraint["column_names"] == ["room_number"]
        ):
            op.drop_constraint(
                "room_number",
                "rooms",
                type_="unique"
            )
            break

    # Check whether the operator-specific constraint already exists.
    inspector = sa.inspect(bind)
    constraints = inspector.get_unique_constraints("rooms")

    constraint_exists = any(
        constraint["name"] == "uq_room_creator_room_number"
        for constraint in constraints
    )

    if not constraint_exists:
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

    op.create_unique_constraint(
        "room_number",
        "rooms",
        ["room_number"]
    )
