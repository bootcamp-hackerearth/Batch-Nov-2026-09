from datetime import date
from unittest.mock import patch

import pytest
import requests

from loyalty.exceptions import (
    InvalidAmountError,
    InvalidPointsError,
    InsufficientPointsError,
    InvalidLedgerEntryError,
    DuplicateTransactionError
)

from loyalty.domain.earn import earn_points
from loyalty.domain.redeem import redeem_fifo

from loyalty.models.points_ledger import PointsLedger

from loyalty.models.coupon_redemption import (
    CouponRedemption,
    CouponRedemptionStore
)

from loyalty.utils.file_handler import (
    save_json,
    load_json
)

from loyalty.utils.api_client import fetch_json


# Custom exception testing

def test_invalid_amount():

    with pytest.raises(InvalidAmountError):
        earn_points(100, 200)


def test_invalid_points():

    with pytest.raises(InvalidPointsError):
        redeem_fifo([], 100, date.today())


def test_insufficient_points():

    with pytest.raises(InsufficientPointsError):
        redeem_fifo([], 200, date.today())


def test_invalid_ledger_entry():

    with pytest.raises(InvalidLedgerEntryError):

        PointsLedger.create(
            "M001",
            "earn",
            -100,
            "TXN001"
        )


def test_duplicate_transaction():

    store = CouponRedemptionStore()

    record = CouponRedemption.create(
        "SAVE20",
        "M001",
        "TXN001",
        200
    )

    store.add(record)

    with pytest.raises(DuplicateTransactionError):
        store.add(record)


# File handling testing

def test_save_and_load_json(tmp_path):

    path = tmp_path / "member.json"

    data = {
        "member_id": "M001",
        "points": 500
    }

    save_json(str(path), data)

    assert load_json(str(path)) == data


def test_missing_file(tmp_path):

    path = tmp_path / "missing.json"

    assert load_json(str(path)) == {}


def test_date_serialization(tmp_path):

    path = tmp_path / "date.json"

    save_json(
        str(path),
        {"created_at": date(2026, 12, 1)}
    )

    assert load_json(str(path)) == {
        "created_at": "2026-12-01"
    }


# Requests library testing

@patch("loyalty.utils.api_client.requests.get")
def test_api_success(mock_get):

    mock_get.return_value.json.return_value = {
        "id": 1
    }

    result = fetch_json("https://example.com")

    assert result["id"] == 1

    mock_get.assert_called_once_with(
        "https://example.com",
        timeout=5.0
    )

    mock_get.return_value.raise_for_status.assert_called_once()


@patch("loyalty.utils.api_client.sleep")
@patch("loyalty.utils.api_client.requests.get")
def test_api_timeout(mock_get, mock_sleep):

    mock_get.side_effect = requests.Timeout

    with pytest.raises(ConnectionError):
        fetch_json("https://example.com")

    assert mock_get.call_count == 3
    assert mock_sleep.call_count == 2


@patch("loyalty.utils.api_client.sleep")
@patch("loyalty.utils.api_client.requests.get")
def test_api_retry_success(mock_get, mock_sleep):

    response = mock_get.return_value

    response.json.return_value = {"id": 1}

    mock_get.side_effect = [
        requests.ConnectionError,
        response
    ]

    result = fetch_json("https://example.com")

    assert result["id"] == 1
    assert mock_get.call_count == 2

    mock_sleep.assert_called_once_with(1)


@patch("loyalty.utils.api_client.requests.get")
def test_http_error(mock_get):

    mock_get.return_value.raise_for_status.side_effect = (
        requests.HTTPError
    )

    with pytest.raises(ConnectionError):
        fetch_json("https://example.com")

    assert mock_get.call_count == 1


def test_invalid_timeout():

    with pytest.raises(ValueError):
        fetch_json(
            "https://example.com",
            timeout=0
        )


def test_invalid_retry_count():

    with pytest.raises(ValueError):
        fetch_json(
            "https://example.com",
            max_attempts=0
        )