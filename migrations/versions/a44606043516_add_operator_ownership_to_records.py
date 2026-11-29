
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


def add_ownership(table):
    """Add created_by and its users foreign key if missing."""

    bind = op.get_bind()
    inspector = sa.inspect(bind)

    columns = {
        column["name"]
        for column in inspector.get_columns(table)
    }

    if "created_by" not in columns:
        op.add_column(
            table,
            sa.Column("created_by", sa.Integer(), nullable=True)
        )

    inspector = sa.inspect(bind)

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


def drop_global_unique_index(table, index_name):
    """Remove an existing global unique index if present."""

    inspector = sa.inspect(op.get_bind())

    indexes = {
        index["name"]: index
        for index in inspector.get_indexes(table)
    }

    if index_name in indexes:
        op.drop_index(index_name, table_name=table)


def has_unique_columns(table, columns):
    """Check whether a unique index already exists for these columns."""

    inspector = sa.inspect(op.get_bind())

    for index in inspector.get_indexes(table):
        if index.get("unique") and index.get("column_names") == columns:
            return True

    for constraint in inspector.get_unique_constraints(table):
        if constraint.get("column_names") == columns:
            return True

    return False


def add_unique_constraint_if_missing(table, name, columns):
    if not has_unique_columns(table, columns):
        op.create_unique_constraint(name, table, columns)


def upgrade():

    # 1. Add operator ownership.
    # rooms.created_by already exists, so it will not be duplicated.

    for table in ["rooms", "tenants", "bookings", "payments"]:
        add_ownership(table)

    # 2. Remove global booking code uniqueness.

    drop_global_unique_index("bookings", "booking_code")

    add_unique_constraint_if_missing(
        "bookings",
        "uq_booking_operator_code",
        ["created_by", "booking_code"]
    )

    # 3. Remove global invoice number uniqueness.

    drop_global_unique_index(
        "payments",
        "ix_payments_invoice_number"
    )

    add_unique_constraint_if_missing(
        "payments",
        "uq_payment_operator_invoice",
        ["created_by", "invoice_number"]
    )

    # 4. Remove global tenant code uniqueness.

    drop_global_unique_index("tenants", "tenant_code")

    add_unique_constraint_if_missing(
        "tenants",
        "uq_tenant_operator_code",
        ["created_by", "tenant_code"]
    )

    # 5. Tenant ID card uniqueness within each operator.

    add_unique_constraint_if_missing(
        "tenants",
        "uq_tenant_operator_id_card",
        ["created_by", "id_card_number"]
    )


def downgrade():
    raise RuntimeError(
        "Downgrade blocked to protect existing operator-specific records."
    )
