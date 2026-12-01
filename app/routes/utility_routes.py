
from datetime import datetime, timezone
from decimal import Decimal, InvalidOperation

from flask import (
    Blueprint,
    render_template,
    request,
    redirect,
    url_for,
    flash
)
from flask_login import login_required, current_user

from app.extensions import db
from app.models.utility_rate import UtilityRate
from app.models.user import User


utility_bp = Blueprint(
    "utilities",
    __name__,
    url_prefix="/utilities"
)


# ==========================================================
# HELPERS
# ==========================================================

def is_admin():
    return current_user.is_admin()


def get_selected_operator_id():
    """
    Operators manage their own rates.
    Admin selects which Operator owns the rates.
    """

    if not is_admin():
        return current_user.user_id

    operator_id = request.values.get("operator_id", type=int)

    if not operator_id:
        return None

    operator = User.query.filter_by(
        user_id=operator_id,
        role="Operator"
    ).first()

    if not operator:
        return None

    return operator.user_id


def validate_price(value):
    price = Decimal(value)

    if (
        not price.is_finite()
        or price <= 0
        or price.as_tuple().exponent < -2
    ):
        raise ValueError("Invalid utility price.")

    return price


# ==========================================================
# UTILITY MANAGEMENT
# ==========================================================

@utility_bp.route("/", methods=["GET", "POST"])
@login_required
def utility_management():

    admin = is_admin()

    operators = []

    if admin:
        operators = User.query.filter_by(
            role="Operator"
        ).order_by(
            User.full_name.asc()
        ).all()

    selected_operator_id = get_selected_operator_id()

    if admin and not selected_operator_id and operators:
        selected_operator_id = operators[0].user_id

    if request.method == "POST":

        if not selected_operator_id:
            flash(
                "Please select an Operator first.",
                "danger"
            )
            return redirect(url_for("utilities.utility_management"))

        try:
            water_price = validate_price(
                request.form.get("water_price", "").strip()
            )

            electricity_price = validate_price(
                request.form.get("electricity_price", "").strip()
            )

            garbage_price = validate_price(
                request.form.get("garbage_price", "").strip()
            )

        except (InvalidOperation, ValueError):
            flash(
                "Please enter valid prices greater than zero, "
                "with up to 2 decimal places.",
                "danger"
            )

            return redirect(
                url_for(
                    "utilities.utility_management",
                    operator_id=selected_operator_id
                    if admin else None
                )
            )

        today = datetime.now(timezone.utc).date()
        now = datetime.now(timezone.utc)

        try:
            rates = [
                UtilityRate(
                    created_by=selected_operator_id,
                    utility_type="Water",
                    unit="m³",
                    price_per_unit=water_price,
                    effective_from=today,
                    created_at=now
                ),

                UtilityRate(
                    created_by=selected_operator_id,
                    utility_type="Electricity",
                    unit="kWh",
                    price_per_unit=electricity_price,
                    effective_from=today,
                    created_at=now
                ),

                UtilityRate(
                    created_by=selected_operator_id,
                    utility_type="Garbage",
                    unit="bag",
                    price_per_unit=garbage_price,
                    effective_from=today,
                    created_at=now
                )
            ]

            db.session.add_all(rates)
            db.session.commit()

            flash(
                "Utility prices updated successfully!",
                "success"
            )

        except Exception:
            db.session.rollback()

            flash(
                "Unable to update utility prices. Please try again.",
                "danger"
            )

        return redirect(
            url_for(
                "utilities.utility_management",
                operator_id=selected_operator_id
                if admin else None
            )
        )

    # ======================================================
    # LOAD LATEST RATES
    # ======================================================

    latest_rates = {}

    if selected_operator_id:

        for utility_type in [
            "Water",
            "Electricity",
            "Garbage"
        ]:

            latest_rates[utility_type] = (
                UtilityRate.query
                .filter_by(
                    created_by=selected_operator_id,
                    utility_type=utility_type
                )
                .order_by(
                    UtilityRate.effective_from.desc(),
                    UtilityRate.created_at.desc(),
                    UtilityRate.rate_id.desc()
                )
                .first()
            )

        rate_history = (
            UtilityRate.query
            .filter_by(
                created_by=selected_operator_id
            )
            .order_by(
                UtilityRate.created_at.desc(),
                UtilityRate.rate_id.desc()
            )
            .all()
        )

    else:
        rate_history = []

    return render_template(
        "utilities/index.html",
        latest_rates=latest_rates,
        rate_history=rate_history,
        operators=operators,
        selected_operator_id=selected_operator_id
    )
