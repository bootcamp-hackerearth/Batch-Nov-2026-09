"""Tests for the 00:30 IST expiry and 01:00 IST tier scheduler."""

from __future__ import annotations

from datetime import datetime

from app.jobs.scheduler import (
    EXPIRY_SCHEDULE_IST,
    IST,
    TIER_SCHEDULE_IST,
    next_run_ist,
    start_scheduler,
)


def test_next_run_ist_schedules_same_day_when_upcoming():
    now = datetime(2026, 12, 21, 0, 10, tzinfo=IST)

    expiry_next = next_run_ist(EXPIRY_SCHEDULE_IST, now)
    tier_next = next_run_ist(TIER_SCHEDULE_IST, now)

    assert expiry_next == datetime(2026, 12, 21, 0, 30, tzinfo=IST)
    assert tier_next == datetime(2026, 12, 21, 1, 0, tzinfo=IST)


def test_next_run_ist_rolls_to_next_day_after_cutoff():
    now = datetime(2026, 12, 21, 1, 15, tzinfo=IST)

    expiry_next = next_run_ist(EXPIRY_SCHEDULE_IST, now)
    tier_next = next_run_ist(TIER_SCHEDULE_IST, now)

    assert expiry_next == datetime(2026, 12, 22, 0, 30, tzinfo=IST)
    assert tier_next == datetime(2026, 12, 22, 1, 0, tzinfo=IST)


def test_scheduler_disabled_in_testing_mode(app):
    assert start_scheduler(app) is None
