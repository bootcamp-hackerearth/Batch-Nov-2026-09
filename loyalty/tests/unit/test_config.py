from loyalty import config

def test_database_configuration():
    assert config.DATABASE_URL == "postgresql://localhost/loyalty"

def test_points_configuration():
    assert config.POINTS_PER_100_INR == 1
    assert config.POINT_VALUE_INR == 0.25
    assert config.MIN_REDEEM_POINTS == 200
    assert config.EXPIRY_DAYS == 365


def test_membership_tier_configuration():
    assert config.GOLD_THRESHOLD == 5000
    assert config.PLATINUM_THRESHOLD == 20000


def test_campaign_alert_configuration():
    assert config.ALERT_THRESHOLD_PCT == 80