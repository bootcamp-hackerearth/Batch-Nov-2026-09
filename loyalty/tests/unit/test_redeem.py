"""F-02 Redeem points - FIFO (domain/redeem.py)."""
from datetime import datetime, timedelta
from decimal import Decimal

import pytest

from domain.errors import (
    InsufficientBalanceError,
    InvalidInputError,
    StackingNotAllowedError,
)
from domain.ledger import get_available_points
from domain.redeem import plan_fifo_consumption, redeem_points, redeem_points_with_summary
from models.points_ledger import PointsLedger

NOW = datetime(2026, 6, 1, 12, 0)


def earn(points, days_ago=1, member="M001", **kw):
    return PointsLedger(member_id=member, entry_type="earn", points=points,
                        created_at=NOW - timedelta(days=days_ago), **kw)


def debit(kind, points, days_ago=1, member="M001"):
    return PointsLedger(member_id=member, entry_type=kind, points=points,
                        created_at=NOW - timedelta(days=days_ago))


# ---- successful redemption --------------------------------------------------
def test_valid_redemption():
    result = redeem_points([earn(300)], "M001", 200, NOW)
    assert result.points == -200
    assert result.entry_type == "redeem"
    assert result.member_id == "M001"
    assert result.created_at == NOW


def test_can_redeem_the_whole_balance():
    assert redeem_points([earn(300)], "M001", 300, NOW).points == -300


def test_previous_redemption_is_deducted():
    ledger = [earn(500, 2), debit("redeem", -200, 1)]
    assert redeem_points(ledger, "M001", 300, NOW).points == -300
    with pytest.raises(InsufficientBalanceError):
        redeem_points(ledger, "M001", 350, NOW)


def test_source_ref_is_stored_or_generated():
    assert redeem_points([earn(300)], "M001", 200, NOW, source_ref="TXN-9").source_ref == "TXN-9"
    assert redeem_points([earn(300)], "M001", 200, NOW).source_ref.startswith("REDEEM-")


# ---- validation (422) ---------------------------------------------------------
@pytest.mark.parametrize("points, text", [(150, "minimum"), (275, "multiples of 50"),
                                          (0, "minimum"), (-200, "minimum")])
def test_invalid_points_are_422(points, text):
    with pytest.raises(InvalidInputError, match=text) as err:
        redeem_points([earn(1000)], "M001", points, NOW)
    assert err.value.status_code == 422


@pytest.mark.parametrize("points", [250.5, "200", None, True])
def test_non_integer_points_rejected(points):
    with pytest.raises(InvalidInputError):
        redeem_points([earn(1000)], "M001", points, NOW)


# ---- balance rules (409) -----------------------------------------------------
def test_insufficient_balance_is_409():
    with pytest.raises(InsufficientBalanceError, match="insufficient") as err:
        redeem_points([earn(200)], "M001", 250, NOW)
    assert err.value.status_code == 409


def test_empty_ledger_is_insufficient():
    with pytest.raises(InsufficientBalanceError):
        redeem_points([], "M001", 200, NOW)


def test_expired_points_cannot_be_redeemed():
    ledger = [earn(300, days_ago=10, expires_at=NOW - timedelta(days=1))]
    with pytest.raises(InsufficientBalanceError):
        redeem_points(ledger, "M001", 200, NOW)


def test_points_with_no_expires_at_expire_after_365_days():
    with pytest.raises(InsufficientBalanceError):
        redeem_points([earn(300, days_ago=400)], "M001", 200, NOW)
    assert redeem_points([earn(300, days_ago=300)], "M001", 200, NOW).points == -200


def test_points_expiring_exactly_now_are_not_redeemable():
    ledger = [earn(300, days_ago=10, expires_at=NOW)]
    with pytest.raises(InsufficientBalanceError):
        redeem_points(ledger, "M001", 200, NOW)


def test_other_members_points_are_not_used():
    ledger = [earn(1000, member="M002")]
    with pytest.raises(InsufficientBalanceError):
        redeem_points(ledger, "M001", 200, NOW)


def test_reverse_entries_reduce_the_balance():
    ledger = [earn(300, 5), debit("reverse", -300, 2)]
    with pytest.raises(InsufficientBalanceError):
        redeem_points(ledger, "M001", 200, NOW)


def test_second_request_after_first_is_rejected_T03():
    ledger = [earn(300)]
    ledger.append(redeem_points(ledger, "M001", 200, NOW))
    with pytest.raises(InsufficientBalanceError):
        redeem_points(ledger, "M001", 200, NOW)
    assert get_available_points(ledger, "M001", NOW) == 100


# ---- R-05: one points redemption per transaction ----------------------------------
def test_only_one_points_redemption_per_transaction():
    ledger = [earn(1000)]
    ledger.append(redeem_points(ledger, "M001", 200, NOW, source_ref="TXN-1"))
    with pytest.raises(StackingNotAllowedError, match="stacking not allowed"):
        redeem_points(ledger, "M001", 200, NOW, source_ref="TXN-1")
    assert redeem_points(ledger, "M001", 200, NOW, source_ref="TXN-2").points == -200


# ---- FIFO -----------------------------------------------------------------------
def test_fifo_plan_consumes_oldest_first():
    ledger = [earn(100, days_ago=30), earn(300, days_ago=10)]
    plan = plan_fifo_consumption(ledger, "M001", 200, NOW)
    assert [p["points_taken"] for p in plan] == [100, 100]
    assert plan[0]["earned_at"] < plan[1]["earned_at"]


def test_fifo_plan_skips_expired_and_already_consumed_points():
    old = earn(100, days_ago=400)                         # expired
    first = earn(300, days_ago=30)
    second = earn(300, days_ago=10)
    ledger = [old, first, second, debit("redeem", -250, 5)]
    plan = plan_fifo_consumption(ledger, "M001", 100, NOW)
    # 250 already consumed from `first`, so 50 are left there, then 50 from `second`
    assert [(p["earn_entry_id"], p["points_taken"]) for p in plan] == [
        (first.entry_id, 50), (second.entry_id, 50)]


def test_fifo_order_does_not_depend_on_list_order():
    newer, older = earn(300, days_ago=10), earn(100, days_ago=30)
    plan = plan_fifo_consumption([newer, older], "M001", 200, NOW)
    assert plan[0]["earn_entry_id"] == older.entry_id


# ---- summary (T-02) -----------------------------------------------------------------
def test_summary_returns_value_balance_and_fifo_plan():
    result = redeem_points_with_summary([earn(500)], "M001", 200, NOW)
    assert result["inr_value"] == Decimal("50.00")
    assert result["balance"] == 300
    assert result["points_redeemed"] == 200
    assert result["entry"].points == -200
    assert [p["points_taken"] for p in result["fifo"]] == [200]


# ---- purity ---------------------------------------------------------------------------
def test_redeem_does_not_modify_the_ledger():
    ledger = [earn(500)]
    redeem_points(ledger, "M001", 200, NOW)
    redeem_points_with_summary(ledger, "M001", 200, NOW)
    assert len(ledger) == 1