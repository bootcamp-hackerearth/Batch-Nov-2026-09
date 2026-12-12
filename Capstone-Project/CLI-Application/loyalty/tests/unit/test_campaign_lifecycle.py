from datetime import date

import pytest

from loyalty.models.campaign import Campaign


@pytest.fixture
def campaign():
    return Campaign.create(
        "C001",
        100000,
        date(2026, 12, 1),
        date(2026, 12, 31)
    )


def test_campaign_creation(campaign):
    assert campaign.campaign_id == "C001"
    assert campaign.budget_inr == 100000


def test_default_alert_threshold(campaign):
    assert campaign.alert_threshold_pct == 80


def test_initial_status(campaign):
    assert campaign.status == "planned"


def test_before_start_date(campaign):
    campaign.update_status(date(2026, 11, 30))

    assert campaign.status == "planned"


def test_campaign_start(campaign):
    campaign.update_status(date(2026, 12, 1))

    assert campaign.status == "live"


def test_campaign_live(campaign):
    campaign.update_status(date(2026, 12, 15))

    assert campaign.status == "live"


def test_campaign_closure(campaign):
    campaign.update_status(
        date(2026, 12, 31),
        200000,
        30000
    )

    assert campaign.status == "closed"


# T-07 Acceptance Test

def test_t07_budget_alert(campaign):

    report = campaign.liability_report(
        200000,
        30000
    )

    assert report["liability_inr"] == 80000
    assert report["percent_used"] == 80
    assert report["alert"] is True


@pytest.mark.parametrize("liability, expected", [
    (0, False),
    (79000, False),
    (79999, False),
    (80000, True),
    (81000, True),
    (100000, True),
    (120000, True)
])
def test_alert_boundaries(campaign, liability, expected):

    report = campaign.liability_report(
        0,
        liability
    )

    assert report["alert"] is expected


def test_frozen_liability(campaign):

    campaign.update_status(
        date(2026, 12, 31),
        200000,
        30000
    )

    report = campaign.liability_report(
        300000,
        50000
    )

    assert report["liability_inr"] == 80000


def test_closed_campaign_cannot_reopen(campaign):

    campaign.update_status(date(2026, 12, 31))

    campaign.update_status(date(2026, 12, 15))

    assert campaign.status == "closed"


def test_frozen_report_protection(campaign):

    campaign.update_status(
        date(2026, 12, 31),
        200000,
        30000
    )

    report = campaign.liability_report(0, 0)

    report["liability_inr"] = 0

    new_report = campaign.liability_report(0, 0)

    assert new_report["liability_inr"] == 80000


@pytest.mark.parametrize("budget", [
    0,
    -1000,
    float("inf"),
    float("nan")
])
def test_invalid_budget(budget):

    with pytest.raises(ValueError):
        Campaign.create(
            "C001",
            budget,
            date(2026, 12, 1),
            date(2026, 12, 31)
        )


def test_invalid_campaign_dates():

    with pytest.raises(ValueError):
        Campaign.create(
            "C001",
            100000,
            date(2026, 12, 31),
            date(2026, 12, 1)
        )


@pytest.mark.parametrize("threshold", [
    0,
    -10,
    101
])
def test_invalid_alert_threshold(threshold):

    with pytest.raises(ValueError):
        Campaign.create(
            "C001",
            100000,
            date(2026, 12, 1),
            date(2026, 12, 31),
            threshold
        )


def test_custom_alert_threshold():

    campaign = Campaign.create(
        "C002",
        100000,
        date(2026, 12, 1),
        date(2026, 12, 31),
        90
    )

    assert campaign.liability_report(
        0, 80000
    )["alert"] is False

    assert campaign.liability_report(
        0, 90000
    )["alert"] is True


def test_campaign_str(campaign):

    assert "C001" in str(campaign)
    assert "planned" in str(campaign)


def test_campaign_repr(campaign):

    assert "Campaign(" in repr(campaign)
    assert "C001" in repr(campaign)