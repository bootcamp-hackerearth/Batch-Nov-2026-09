"""Background IST scheduler for daily expiry (00:30 IST) and tier (01:00 IST) jobs."""

from __future__ import annotations

from datetime import datetime, time, timedelta, timezone
import os
import threading
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError

from flask import Flask

from app.domain.expiry import expire_points
from app.domain.tiers import recalculate_tiers

try:
    IST = ZoneInfo("Asia/Kolkata")
except ZoneInfoNotFoundError:
    IST = timezone(timedelta(hours=5, minutes=30), name="IST")

# BRD F-07 & F-03 exact daily schedule in IST
EXPIRY_SCHEDULE_IST = time(hour=0, minute=30)
TIER_SCHEDULE_IST = time(hour=1, minute=0)


def next_run_ist(target_time: time, now_ist: datetime | None = None) -> datetime:
    """Return the next IST datetime matching target_time (today if upcoming, else tomorrow)."""
    current = now_ist.astimezone(IST) if now_ist else datetime.now(IST)
    candidate = datetime.combine(current.date(), target_time, tzinfo=IST)
    if candidate <= current:
        candidate = datetime.combine(current.date() + timedelta(days=1), target_time, tzinfo=IST)
    return candidate


def _run_daily_loop(
    app: Flask,
    job_name: str,
    target_time: time,
    runner,
    stop_event: threading.Event,
) -> None:
    """Daemon loop sleeping until each scheduled IST timestamp and running the job."""
    while not stop_event.is_set():
        now = datetime.now(IST)
        next_at = next_run_ist(target_time, now)
        wait_seconds = max((next_at - now).total_seconds(), 1.0)
        if stop_event.wait(timeout=wait_seconds):
            break
        with app.app_context():
            try:
                runner(as_of_date=next_at.date())
            except Exception:
                app.logger.exception("Scheduled job %s failed", job_name)


def start_scheduler(app: Flask) -> threading.Event | None:
    """Start daemon threads for 00:30 IST expiry and 01:00 IST tier recalculation.

    Skipped in testing, when ENABLE_SCHEDULER is false, and in Werkzeug's outer
    reloader process so jobs are never duplicated.
    """
    if app.testing or not app.config.get("ENABLE_SCHEDULER", True):
        return None
    if app.debug and os.environ.get("WERKZEUG_RUN_MAIN") != "true":
        return None

    stop_event = threading.Event()
    jobs = (
        ("expiry-0030-ist", EXPIRY_SCHEDULE_IST, expire_points),
        ("tiers-0100-ist", TIER_SCHEDULE_IST, recalculate_tiers),
    )
    for name, target_time, fn in jobs:
        thread = threading.Thread(
            target=_run_daily_loop,
            args=(app, name, target_time, fn, stop_event),
            name=name,
            daemon=True,
        )
        thread.start()

    app.extensions["ist_scheduler_stop"] = stop_event
    return stop_event
