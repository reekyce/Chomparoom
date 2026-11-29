
from datetime import date

from sqlalchemy import select

from app.extensions import db
from app.models.invoice_sequence import InvoiceSequence


def generate_invoice_number():
    """
    Generate invoice numbers in this format:
    INV-2026-0001
    INV-2026-0002

    The sequence resets each year.
    """

    current_year = date.today().year

    try:
        # Lock the sequence row while updating it.
        sequence = db.session.execute(
            select(InvoiceSequence)
            .where(InvoiceSequence.year == current_year)
            .with_for_update()
        ).scalar_one_or_none()

        if sequence is None:
            sequence = InvoiceSequence(
                year=current_year,
                last_number=0
            )
            db.session.add(sequence)
            db.session.flush()

        sequence.last_number += 1

        invoice_number = (
            f"INV-{current_year}-{sequence.last_number:04d}"
        )

        db.session.flush()

        return invoice_number

    except Exception:
        db.session.rollback()
        raise
