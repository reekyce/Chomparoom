
from datetime import date

from sqlalchemy import select

from app.extensions import db
from app.models.invoice_sequence import InvoiceSequence
from app.models.user import User


def generate_invoice_number(operator_id):
    """
    Generate yearly invoice numbers separately for each Operator.

    Example:
    Operator 1: INV-2026-0001
    Operator 1: INV-2026-0002
    Operator 2: INV-2026-0001

    The sequence resets each year for each Operator.
    """

    current_year = date.today().year

    try:
        # Lock the Operator row to prevent simultaneous
        # creation of the first sequence for the same Operator.
        operator = db.session.execute(
            select(User.user_id)
            .where(User.user_id == operator_id)
            .with_for_update()
        ).scalar_one_or_none()

        if operator is None:
            raise ValueError(
                f"Operator {operator_id} does not exist."
            )

        # Find this Operator's sequence for the current year.
        sequence = db.session.execute(
            select(InvoiceSequence)
            .where(
                InvoiceSequence.operator_id == operator_id,
                InvoiceSequence.year == current_year
            )
            .with_for_update()
        ).scalar_one_or_none()

        # Create a new yearly sequence if one does not exist.
        if sequence is None:
            sequence = InvoiceSequence(
                operator_id=operator_id,
                year=current_year,
                last_number=0
            )

            db.session.add(sequence)
            db.session.flush()

        # Generate the next invoice number.
        sequence.last_number += 1

        invoice_number = (
            f"INV-{current_year}-{sequence.last_number:04d}"
        )

        db.session.flush()

        return invoice_number

    except Exception:
        db.session.rollback()
        raise
