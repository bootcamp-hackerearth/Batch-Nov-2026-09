import uuid

from datetime import date, timedelta
from decimal import Decimal

import pytest

from sqlalchemy.exc import IntegrityError, OperationalError

from loyalty.models.campaign import Campaign


# Helper function to create a campaign
def create_campaign(**changes):

    data = {
        "campaign_id": str(uuid.uuid4()),
        "budget_inr": Decimal("100000.00"),
        "start_date": date.today(),
        "end_date": date.today() + timedelta(days=30)
    }

    data.update(changes)

    return Campaign(**data)


# CA-01: Successful campaign creation
def test_create_campaign(session, sample_campaign):

    assert sample_campaign.campaign_id is not None

    assert sample_campaign.budget_inr == Decimal("100000.00")


# CA-02: Default threshold
def test_default_threshold(sample_campaign):

    assert sample_campaign.alert_threshold_pct == 80


# CA-03: Invalid campaign budget
def test_invalid_budget(session):

    campaign = create_campaign(
        budget_inr=Decimal("-1000.00")
    )

    session.add(campaign)

    with pytest.raises(
        (IntegrityError, OperationalError)
    ) as exc_info:

        session.flush()

    assert exc_info.value.orig.args[0] == 3819

    session.rollback()


# CA-04: Invalid alert threshold
def test_invalid_threshold(session):

    campaign = create_campaign(
        alert_threshold_pct=120
    )

    session.add(campaign)

    with pytest.raises(
        (IntegrityError, OperationalError)
    ) as exc_info:

        session.flush()

    assert exc_info.value.orig.args[0] == 3819

    session.rollback()


# CA-05: Invalid date range
def test_invalid_campaign_dates(session):

    campaign = create_campaign(
        end_date=date.today() - timedelta(days=1)
    )

    session.add(campaign)

    with pytest.raises(
        (IntegrityError, OperationalError)
    ) as exc_info:

        session.flush()

    assert exc_info.value.orig.args[0] == 3819

    session.rollback()