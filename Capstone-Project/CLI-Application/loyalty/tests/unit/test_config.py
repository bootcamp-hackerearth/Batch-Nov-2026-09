
from loyalty import config


def test_database_url(monkeypatch):
    import importlib

    monkeypatch.setenv(
        "DATABASE_URL", "postgresql://localhost/loyalty"
    )
    try:
        importlib.reload(config)
        assert config.DATABASE_URL == "postgresql://localhost/loyalty"
    finally:
        monkeypatch.undo()
        importlib.reload(config)


def test_points_per_100_inr():
    assert config.POINTS_PER_100_INR == 1


def test_point_value_inr():
    assert config.POINT_VALUE_INR == 0.25


def test_min_redeem_points():
    assert config.MIN_REDEEM_POINTS == 200


def test_expiry_days():
    assert config.EXPIRY_DAYS == 365


def test_gold_threshold():
    assert config.GOLD_THRESHOLD == 5000


def test_platinum_threshold():
    assert config.PLATINUM_THRESHOLD == 20000


def test_alert_threshold():
    assert config.ALERT_THRESHOLD_PCT == 80


def test_configuration_data_types():
    assert isinstance(config.DATABASE_URL, str)
    assert type(config.POINTS_PER_100_INR) is int
    assert type(config.POINT_VALUE_INR) is float
    assert type(config.MIN_REDEEM_POINTS) is int
    assert type(config.EXPIRY_DAYS) is int
    assert type(config.GOLD_THRESHOLD) is int
    assert type(config.PLATINUM_THRESHOLD) is int
    assert type(config.ALERT_THRESHOLD_PCT) is int

