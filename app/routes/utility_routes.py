
from datetime import datetime, timezone
from decimal import Decimal, InvalidOperation

from flask import Blueprint, render_template, request, redirect, url_for, flash
from flask_login import login_required

from app.extensions import db
from app.models.utility_rate import UtilityRate


utility_bp = Blueprint(
    "utilities",
    __name__,
    url_prefix="/utilities"
)


@utility_bp.route("/", methods=["GET", "POST"])
@login_required
def utility_management():

    if request.method == "POST":
        water_price = request.form.get("water_price", "").strip()
        electricity_price = request.form.get("electricity_price", "").strip()
        garbage_price = request.form.get("garbage_price", "").strip()

        try:
            water_price = Decimal(water_price)
            electricity_price = Decimal(electricity_price)
            garbage_price = Decimal(garbage_price)

            if (
                not water_price.is_finite()
                or not electricity_price.is_finite()
                or not garbage_price.is_finite()
                or water_price <= 0
                or electricity_price <= 0
                or garbage_price <= 0
            ):
                raise ValueError

            if (
                water_price.as_tuple().exponent < -2
                or electricity_price.as_tuple().exponent < -2
                or garbage_price.as_tuple().exponent < -2
            ):
                raise ValueError

        except (InvalidOperation, ValueError):
            flash(
                "Please enter valid prices greater than zero, with up to 2 decimal places.",
                "danger"
            )
            return redirect(url_for("utilities.utility_management"))

        today = datetime.now(timezone.utc).date()
        now = datetime.now(timezone.utc)

        try:
            water_rate = UtilityRate(
                utility_type="Water",
                unit="m³",
                price_per_unit=water_price,
                effective_from=today,
                created_at=now
            )

            electricity_rate = UtilityRate(
                utility_type="Electricity",
                unit="kWh",
                price_per_unit=electricity_price,
                effective_from=today,
                created_at=now
            )

            garbage_rate = UtilityRate(
                utility_type="Garbage",
                unit="bag",
                price_per_unit=garbage_price,
                effective_from=today,
                created_at=now
            )

            db.session.add_all([water_rate, electricity_rate, garbage_rate])
            db.session.commit()

            flash("Utility prices updated successfully!", "success")

        except Exception:
            db.session.rollback()
            flash("Unable to update utility prices. Please try again.", "danger")

        return redirect(url_for("utilities.utility_management"))

    latest_rates = {}

    for utility_type in ["Water", "Electricity", "Garbage"]:
        latest_rates[utility_type] = UtilityRate.query.filter_by(
            utility_type=utility_type
        ).order_by(
            UtilityRate.effective_from.desc(),
            UtilityRate.created_at.desc(),
            UtilityRate.rate_id.desc()
        ).first()

    rate_history = UtilityRate.query.order_by(
        UtilityRate.created_at.desc(),
        UtilityRate.rate_id.desc()
    ).all()

    return render_template(
        "utilities/index.html",
        latest_rates=latest_rates,
        rate_history=rate_history
    )
