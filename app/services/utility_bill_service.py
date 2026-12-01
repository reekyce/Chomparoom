
from decimal import Decimal, ROUND_HALF_UP

from app.extensions import db
from app.models.booking import Booking
from app.models.meter_reading import MeterReading
from app.models.utility_bill import UtilityBill
from app.models.utility_rate import UtilityRate


# ==========================================================
# HELPERS
# ==========================================================

def to_decimal(value):
    return Decimal(str(value if value is not None else 0))


def money(value):
    return to_decimal(value).quantize(
        Decimal("0.01"),
        rounding=ROUND_HALF_UP
    )


# ==========================================================
# GET PREVIOUS METER READING
# ==========================================================

def get_previous_reading(booking, reading):
    return (
        MeterReading.query
        .filter(
            MeterReading.booking_id == booking.booking_id,
            MeterReading.reading_date < reading.reading_date
        )
        .order_by(MeterReading.reading_date.desc())
        .first()
    )


# ==========================================================
# GET UTILITY RATE
# ==========================================================

def get_applicable_rate(operator_id, utility_type, reading_date):
    return (
        UtilityRate.query
        .filter(
            UtilityRate.created_by == operator_id,
            UtilityRate.utility_type.ilike(utility_type),
            UtilityRate.effective_from <= reading_date
        )
        .order_by(UtilityRate.effective_from.desc())
        .first()
    )


# ==========================================================
# CREATE ONE UTILITY BILL
# ==========================================================

def create_utility_bill(
    booking,
    utility_type,
    period_start,
    period_end,
    previous_reading,
    current_reading
):
    existing = UtilityBill.query.filter_by(
        booking_id=booking.booking_id,
        utility_type=utility_type,
        period_start=period_start,
        period_end=period_end
    ).first()

    if existing:
        return existing

    rate = get_applicable_rate(
        booking.created_by,
        utility_type,
        period_end
    )

    if not rate:
        raise ValueError(
            f"No applicable {utility_type} rate was found."
        )

    previous_value = to_decimal(previous_reading)
    current_value = to_decimal(current_reading)

    if current_value < previous_value:
        raise ValueError(
            f"{utility_type} meter reading cannot decrease."
        )

    consumption = current_value - previous_value

    amount = money(
        consumption * to_decimal(rate.price_per_unit)
    )

    bill = UtilityBill(
        booking_id=booking.booking_id,
        room_id=booking.room_id,
        utility_type=utility_type,
        period_start=period_start,
        period_end=period_end,
        previous_reading=previous_value,
        current_reading=current_value,
        consumption=consumption,
        rate=rate.price_per_unit,
        amount=amount,
        currency="USD",
        status="Pending",
        created_by=booking.created_by
    )

    db.session.add(bill)

    return bill


# ==========================================================
# GENERATE WATER AND ELECTRICITY BILLS
# ==========================================================

def generate_utility_bills(reading_id, operator_id):
    """
    Generate water and electricity bills from one meter reading.

    Returns the two bills.
    """

    reading = MeterReading.query.filter_by(
        reading_id=reading_id,
        recorded_by=operator_id
    ).first()

    if not reading:
        raise ValueError("Meter reading not found.")

    booking = Booking.query.filter_by(
        booking_id=reading.booking_id,
        created_by=operator_id,
        is_move_in_completed=True
    ).first()

    if not booking:
        raise ValueError(
            "Booking not found or move-in is incomplete."
        )

    previous = get_previous_reading(booking, reading)

    if previous:
        period_start = previous.reading_date

        previous_water = previous.water_reading
        previous_electricity = previous.electricity_reading

    else:
        period_start = booking.actual_move_in_date

        previous_water = (
            booking.move_in_water_reading
            if booking.move_in_water_reading is not None
            else Decimal("0")
        )

        previous_electricity = (
            booking.move_in_electricity_reading
            if booking.move_in_electricity_reading is not None
            else Decimal("0")
        )

    if reading.reading_date <= period_start:
        raise ValueError(
            "Reading date must be after the billing period start."
        )

    try:
        water_bill = create_utility_bill(
            booking=booking,
            utility_type="Water",
            period_start=period_start,
            period_end=reading.reading_date,
            previous_reading=previous_water,
            current_reading=reading.water_reading
        )

        electricity_bill = create_utility_bill(
            booking=booking,
            utility_type="Electricity",
            period_start=period_start,
            period_end=reading.reading_date,
            previous_reading=previous_electricity,
            current_reading=reading.electricity_reading
        )

        db.session.commit()

        return {
            "water_bill": water_bill,
            "electricity_bill": electricity_bill
        }

    except Exception:
        db.session.rollback()
        raise


# ==========================================================
# GET BOOKING UTILITY BILLS
# ==========================================================

def get_booking_utility_bills(booking_id, operator_id):
    return (
        UtilityBill.query
        .filter_by(
            booking_id=booking_id,
            created_by=operator_id
        )
        .order_by(
            UtilityBill.period_end.desc(),
            UtilityBill.utility_type.asc()
        )
        .all()
    )
