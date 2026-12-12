
"""Add payment transaction model

Revision ID: 331561b332ee
Revises: 43c3025f7473
"""

from alembic import op
import sqlalchemy as sa


revision = "331561b332ee"
down_revision = "43c3025f7473"
branch_labels = None
depends_on = None


def get_inspector():
    return sa.inspect(op.get_bind())


def get_columns(table):
    return {
        column["name"]
        for column in get_inspector().get_columns(table)
    }


def get_indexes(table):
    return {
        index["name"]: index
        for index in get_inspector().get_indexes(table)
    }


def foreign_key_exists(
    table,
    columns,
    referred_table,
    referred_columns
):
    return any(
        fk.get("constrained_columns") == columns
        and fk.get("referred_table") == referred_table
        and fk.get("referred_columns") == referred_columns
        for fk in get_inspector().get_foreign_keys(table)
    )


def create_index_if_missing(
    table,
    index_name,
    columns
):
    inspector = get_inspector()
    indexes = inspector.get_indexes(table)

    for index in indexes:
        if index["name"] == index_name:
            if index.get("column_names") != columns:
                raise RuntimeError(
                    f"Index {index_name} exists with incorrect columns."
                )
            return

    op.create_index(
        index_name,
        table,
        columns,
        unique=False
    )


def create_foreign_key_if_missing(
    table,
    columns,
    referred_table,
    referred_columns,
    name,
    ondelete=None
):
    if not foreign_key_exists(
        table,
        columns,
        referred_table,
        referred_columns
    ):
        op.create_foreign_key(
            name,
            table,
            referred_table,
            columns,
            referred_columns,
            ondelete=ondelete
        )


def upgrade():

    # 1. Verify referenced tables.
    inspector = get_inspector()

    for table in ["payments", "users"]:
        if not inspector.has_table(table):
            raise RuntimeError(
                f"Required table '{table}' does not exist."
            )

    payment_columns = get_columns("payments")

    if "payment_id" not in payment_columns:
        raise RuntimeError(
            "payments.payment_id does not exist."
        )

    if "payment_status" not in payment_columns:
        raise RuntimeError(
            "payments.payment_status does not exist. "
            "Apply its column migration first."
        )

    user_columns = get_columns("users")

    if "user_id" not in user_columns:
        raise RuntimeError(
            "users.user_id does not exist."
        )

    # 2. Create payment_transactions table.
    inspector = get_inspector()

    if not inspector.has_table("payment_transactions"):
        op.create_table(
            "payment_transactions",
            sa.Column(
                "transaction_id",
                sa.Integer(),
                primary_key=True,
                nullable=False
            ),
            sa.Column(
                "payment_id",
                sa.Integer(),
                nullable=False
            ),
            sa.Column(
                "amount",
                sa.Numeric(10, 2),
                nullable=False
            ),
            sa.Column(
                "payment_method",
                sa.String(30),
                nullable=False
            ),
            sa.Column(
                "transaction_reference",
                sa.String(100),
                nullable=True
            ),
            sa.Column(
                "status",
                sa.String(20),
                nullable=False,
                server_default="Pending"
            ),
            sa.Column(
                "notes",
                sa.Text(),
                nullable=True
            ),
            sa.Column(
                "created_by",
                sa.Integer(),
                nullable=True
            ),
            sa.Column(
                "confirmed_by",
                sa.Integer(),
                nullable=True
            ),
            sa.Column(
                "confirmed_at",
                sa.DateTime(),
                nullable=True
            ),
            sa.Column(
                "received_at",
                sa.DateTime(),
                nullable=False
            ),
            sa.Column(
                "created_at",
                sa.DateTime(),
                nullable=False
            ),
            sa.Column(
                "updated_at",
                sa.DateTime(),
                nullable=False
            ),
            sa.ForeignKeyConstraint(
                ["payment_id"],
                ["payments.payment_id"],
                name="fk_payment_transactions_payment_id",
                ondelete="RESTRICT"
            ),
            sa.ForeignKeyConstraint(
                ["created_by"],
                ["users.user_id"],
                name="fk_payment_transactions_created_by"
            ),
            sa.ForeignKeyConstraint(
                ["confirmed_by"],
                ["users.user_id"],
                name="fk_payment_transactions_confirmed_by"
            )
        )

    # 3. Verify existing table columns.
    required_columns = {
        "transaction_id",
        "payment_id",
        "amount",
        "payment_method",
        "transaction_reference",
        "status",
        "notes",
        "created_by",
        "confirmed_by",
        "confirmed_at",
        "received_at",
        "created_at",
        "updated_at"
    }

    existing_columns = get_columns("payment_transactions")

    missing_columns = required_columns - existing_columns

    if missing_columns:
        raise RuntimeError(
            "payment_transactions is missing columns: "
            + ", ".join(sorted(missing_columns))
        )

    # 4. Create indexes.
    create_index_if_missing(
        "payment_transactions",
        "ix_payment_transactions_payment_id",
        ["payment_id"]
    )

    create_index_if_missing(
        "payment_transactions",
        "ix_payment_transactions_status",
        ["status"]
    )

    create_index_if_missing(
        "payment_transactions",
        "ix_payment_transactions_transaction_reference",
        ["transaction_reference"]
    )

    create_index_if_missing(
        "payments",
        "ix_payments_payment_status",
        ["payment_status"]
    )

    # 5. Verify foreign keys.
    create_foreign_key_if_missing(
        "payment_transactions",
        ["payment_id"],
        "payments",
        ["payment_id"],
        "fk_payment_transactions_payment_id",
        ondelete="RESTRICT"
    )

    create_foreign_key_if_missing(
        "payment_transactions",
        ["created_by"],
        "users",
        ["user_id"],
        "fk_payment_transactions_created_by"
    )

    create_foreign_key_if_missing(
        "payment_transactions",
        ["confirmed_by"],
        "users",
        ["user_id"],
        "fk_payment_transactions_confirmed_by"
    )


def downgrade():
    raise RuntimeError(
        "Downgrade blocked: payment transaction records are financial "
        "records and must not be deleted by a migration."
    )
