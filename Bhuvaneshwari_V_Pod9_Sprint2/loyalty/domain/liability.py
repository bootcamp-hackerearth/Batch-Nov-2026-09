from decimal import Decimal, ROUND_HALF_UP

from loyalty.domain.balance import get_remaining_lots


# Official point redemption value
POINT_VALUE_INR = Decimal("0.25")


# Round monetary values to two decimal places
def round_money(value):

    return Decimal(str(value)).quantize(

        Decimal("0.01"),

        rounding=ROUND_HALF_UP
    )


# Calculate remaining points belonging to a campaign
def calculate_points_liability(
    member_entries,
    campaign_id,
    as_of
):

    remaining_points = 0

    for entries in member_entries:

        # Reconstruct points using existing FIFO logic
        lots = get_remaining_lots(
            entries,
            as_of
        )

        for lot in lots:

            # Include only the selected campaign's
            # remaining valid points
            if (

                lot["campaign_id"] == campaign_id

                and lot["expires_at"] >= as_of

            ):

                remaining_points += lot["remaining"]

    return round_money(

        Decimal(remaining_points) * POINT_VALUE_INR
    )


# Estimate outstanding coupon liability
def calculate_coupon_liability(
    coupon,
    total_uses,
    average_discount
):

    remaining_uses = max(

        coupon.max_total_uses - total_uses,

        0
    )

    if coupon.type == "fixed_off":

        estimated_value = Decimal(str(coupon.value))

    elif coupon.type == "percent_off":

        if average_discount is not None:

            estimated_value = Decimal(
                str(average_discount)
            )

        else:

            # Estimate using minimum eligible basket
            estimated_value = (

                Decimal(str(coupon.min_basket_inr))

                * Decimal(str(coupon.value))

                / Decimal("100")
            )

    elif coupon.type == "buy_x_get_y":

        # Historical average discount is used when available
        estimated_value = Decimal(
            str(average_discount or 0)
        )

    else:

        raise ValueError("Unsupported coupon type")

    return round_money(

        Decimal(remaining_uses) * estimated_value
    )


# Calculate total campaign liability and budget alert
def calculate_campaign_summary(
    points_liability,
    coupon_liability,
    budget_inr,
    threshold=80
):

    budget = Decimal(str(budget_inr))

    if budget <= 0:

        raise ValueError(
            "Campaign budget must be greater than zero"
        )

    total_liability = round_money(

        Decimal(str(points_liability))

        + Decimal(str(coupon_liability))
    )

    percent_used = (

        total_liability / budget

    ) * Decimal("100")

    # Compare actual percentage before display rounding
    alert = percent_used >= Decimal(str(threshold))

    return {

        "liability_inr": float(total_liability),

        "budget_inr": float(budget),

        "percent_used": float(
            round_money(percent_used)
        ),

        "alert": alert
    }