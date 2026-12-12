
"""Add operator ownership and operator-specific code uniqueness

Revision ID: a44606043516
Revises: c60afeca8cdd
"""

from alembic import op
import sqlalchemy as sa


revision = "a44606043516"
down_revision = "c60afeca8cdd"
branch_labels = None
depends_on = None


def get_inspector():
    return sa.inspect(op.get_bind())


def add_ownership(table):
    """Add created_by and its users foreign key if missing."""

    inspector = get_inspector()

    columns = {
        column["name"]
        for column in inspector.get_columns(table)
    }

    if "created_by" not in columns:
        op.add_column(
            table,
            sa.Column(
                "created_by",
                sa.Integer(),
                nullable=True
            )
        )

    inspector = get_inspector()

    foreign_keys = inspector.get_foreign_keys(table)

    has_owner_fk = any(
        fk.get("constrained_columns") == ["created_by"]
        and fk.get("referred_table") == "users"
        and fk.get("referred_columns") == ["user_id"]
        for fk in foreign_keys
    )

    if not has_owner_fk:
        op.create_foreign_key(
            f"fk_{table}_created_by_users",
            table,
            "users",
            ["created_by"],
            ["user_id"]
        )


def drop_global_unique(table, column):
    """
    Remove single-column global unique constraints or indexes.
    Preserve unrelated indexes and constraints.
    """

    inspector = get_inspector()

    # Drop unique constraints first.
    for constraint in inspector.get_unique_constraints(table):
        if constraint.get("column_names") == [column]:
            name = constraint.get("name")

            if name:
                op.drop_constraint(
                    name,
                    table,
                    type_="unique"
                )

    inspector = get_inspector()

    # Drop standalone unique indexes if they remain.
    for index in inspector.get_indexes(table):
        if (
            index.get("unique")
            and index.get("column_names") == [column]
            and not index.get("duplicates_constraint")
        ):
            op.drop_index(
                index["name"],
                table_name=table
            )


def has_unique_columns(table, columns):
    inspector = get_inspector()

    for index in inspector.get_indexes(table):
        if (
            index.get("unique")
            and index.get("column_names") == columns
        ):
            return True

    for constraint in inspector.get_unique_constraints(table):
        if constraint.get("column_names") == columns:
            return True

    return False


def add_unique_constraint_if_missing(table, name, columns):
    if not has_unique_columns(table, columns):
        op.create_unique_constraint(
            name,
            table,
            columns
        )


def upgrade():

    # 1. Add operator ownership.
    for table in [
        "rooms",
        "tenants",
        "bookings",
        "payments"
    ]:
        add_ownership(table)

    # 2. Remove global uniqueness.
    drop_global_unique("bookings", "booking_code")
    drop_global_unique("payments", "invoice_number")
    drop_global_unique("tenants", "tenant_code")

    # 3. Add operator-specific uniqueness.
    add_unique_constraint_if_missing(
        "bookings",
        "uq_booking_operator_code",
        ["created_by", "booking_code"]
    )

    add_unique_constraint_if_missing(
        "payments",
        "uq_payment_operator_invoice",
        ["created_by", "invoice_number"]
    )

    add_unique_constraint_if_missing(
        "tenants",
        "uq_tenant_operator_code",
        ["created_by", "tenant_code"]
    )

    # 4. Add tenant ID card uniqueness per operator.
    inspector = get_inspector()

    tenant_columns = {
        column["name"]
        for column in inspector.get_columns("tenants")
    }

    if "id_card_number" not in tenant_columns:
        raise RuntimeError(
            "tenants.id_card_number does not exist. "
            "Apply its migration before this migration."
        )

    add_unique_constraint_if_missing(
        "tenants",
        "uq_tenant_operator_id_card",
        ["created_by", "id_card_number"]
    )


def downgrade():
    raise RuntimeError(
        "Downgrade blocked to protect existing operator-specific records."
    )
