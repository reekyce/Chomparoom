
"""Add payment transaction model

Revision ID: 331561b332ee
Revises: 43c3025f7473
Create Date: 2026-11-06 08:28:19.392149
"""

from alembic import op
import sqlalchemy as sa


revision = "331561b332ee"
down_revision = "43c3025f7473"
branch_labels = None
depends_on = None


def table_exists(inspector, table_name):
    return inspector.has_table(table_name)


def index_exists(inspector, table_name, index_name):
    return any(
        index["name"] == index_name
        for index in inspector.get_indexes(table_name)
    )


def foreign_key_exists(
    inspector,
    table_name,
    columns,
    referred_table,
    referred_columns
):
    return any(
        fk.get("constrained_columns") == columns
        and fk.get("referred_table") == referred_table
        and fk.get("referred_columns") == referred_columns
        for fk in inspector.get_foreign_keys(table_name)
    )


def upgrade():
    bind = op.get_bind()
    inspector = sa.inspect(bind)

    # ------------------------------------------------
    # CREATE PAYMENT TRANSACTIONS TABLE
    # ------------------------------------------------

    if not table_exists(inspector, "payment_transactions"):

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

    # Refresh inspector after table creation.
    inspector = sa.inspect(bind)

    # ------------------------------------------------
    # VERIFY REQUIRED COLUMNS
    # ------------------------------------------------

    if table_exists(inspector, "payment_transactions"):

        existing_columns = {
            column["name"]
            for column in inspector.get_columns("payment_transactions")
        }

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

        missing_columns = required_columns - existing_columns

        if missing_columns:
            raise RuntimeError(
                "payment_transactions exists but is missing columns: "
                + ", ".join(sorted(missing_columns))
                + ". Check the existing table before applying this migration."
            )

    # ------------------------------------------------
    # CREATE PAYMENT TRANSACTION INDEXES
    # ------------------------------------------------

    inspector = sa.inspect(bind)

    transaction_indexes = [
        (
            "ix_payment_transactions_payment_id",
            ["payment_id"]
        ),
        (
            "ix_payment_transactions_status",
            ["status"]
        ),
        (
            "ix_payment_transactions_transaction_reference",
            ["transaction_reference"]
        )
    ]

    for index_name, columns in transaction_indexes:

        if not index_exists(
            inspector,
            "payment_transactions",
            index_name
        ):
            op.create_index(
                index_name,
                "payment_transactions",
                columns,
                unique=False
            )

            inspector = sa.inspect(bind)

    # ------------------------------------------------
    # VERIFY PAYMENT FOREIGN KEYS
    # ------------------------------------------------

    inspector = sa.inspect(bind)

    payment_foreign_keys = [
        (
            ["payment_id"],
            "payments",
            ["payment_id"],
            "fk_payment_transactions_payment_id"
        ),
        (
            ["created_by"],
            "users",
            ["user_id"],
            "fk_payment_transactions_created_by"
        ),
        (
            ["confirmed_by"],
            "users",
            ["user_id"],
            "fk_payment_transactions_confirmed_by"
        )
    ]

    for columns, referred_table, referred_columns, fk_name in payment_foreign_keys:

        if not foreign_key_exists(
            inspector,
            "payment_transactions",
            columns,
            referred_table,
            referred_columns
        ):
            op.create_foreign_key(
                fk_name,
                "payment_transactions",
                referred_table,
                columns,
                referred_columns
            )

            inspector = sa.inspect(bind)

    # ------------------------------------------------
    # CREATE PAYMENT STATUS INDEX
    # ------------------------------------------------

    inspector = sa.inspect(bind)

    if not index_exists(
        inspector,
        "payments",
        "ix_payments_payment_status"
    ):
        op.create_index(
            "ix_payments_payment_status",
            "payments",
            ["payment_status"],
            unique=False
        )


def downgrade():
    # Do not delete financial transaction records automatically.
    raise RuntimeError(
        "Downgrade blocked: payment transaction records are financial "
        "records and must not be deleted by a migration."
    )
