import pytest

from datetime import timedelta
from decimal import Decimal

from sqlalchemy.exc import IntegrityError, OperationalError


# C-01: Successful coupon creation
def test_create_coupon(sample_coupon):

    assert sample_coupon.code is not None

    assert sample_coupon.type == "percent_off"

    assert sample_coupon.value == Decimal("10.00")


# C-02: Default coupon values
def test_coupon_defaults(sample_coupon):

    assert sample_coupon.per_customer_limit == 1

    assert sample_coupon.stackable is False


# C-03: Invalid percentage discount
def test_invalid_percentage(session, sample_coupon):

    sample_coupon.value = Decimal("60.00")

    with pytest.raises(
        (IntegrityError, OperationalError)
    ) as exc_info:

        session.flush()

    assert exc_info.value.orig.args[0] == 3819

    session.rollback()


# C-04: Invalid coupon type
def test_invalid_coupon_type(session, sample_coupon):

    sample_coupon.type = "invalid"

    with pytest.raises(
        (IntegrityError, OperationalError)
    ) as exc_info:

        session.flush()

    assert exc_info.value.orig.args[0] == 3819

    session.rollback()


# C-05: Invalid coupon validity dates
def test_invalid_coupon_dates(session, sample_coupon):

    sample_coupon.valid_to = (
        sample_coupon.valid_from - timedelta(days=1)
    )

    with pytest.raises(
        (IntegrityError, OperationalError)
    ) as exc_info:

        session.flush()

    assert exc_info.value.orig.args[0] == 3819

    session.rollback()


# C-06: Campaign relationship
def test_campaign_relationship(
    sample_coupon,
    sample_campaign
):

    assert (
        sample_coupon.campaign.campaign_id
        == sample_campaign.campaign_id
    )