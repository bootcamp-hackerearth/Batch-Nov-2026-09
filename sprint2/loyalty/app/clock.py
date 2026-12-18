from datetime import datetime


class SystemClock:
    def now(self) -> datetime:
        return datetime.now()


class FixedClock(SystemClock):
    """For tests, e.g. T-06 (run the expiry check on day 366)."""

    def __init__(self, moment: datetime):
        self._moment = moment

    def now(self) -> datetime:
        return self._moment