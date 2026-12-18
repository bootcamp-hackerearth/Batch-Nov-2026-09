
from abc import ABC, abstractmethod
from typing import List

from app.errors import UnprocessableError


class RedemptionRule(ABC):
    """Abstract rule: anything that can accept or reject a points amount."""

    @abstractmethod
    def check(self, points: int) -> None:
        """Raise UnprocessableError if the amount breaks the rule."""


class MinimumPointsRule(RedemptionRule):

    def __init__(self, minimum: int):
        self._minimum = minimum

    def check(self, points):
        if points < self._minimum:
            raise UnprocessableError(
                f"minimum redemption is {self._minimum} points",
                {"points": points, "minimum": self._minimum}
            )


class MultipleOfRule(RedemptionRule):

    def __init__(self, step: int):
        self._step = step

    def check(self, points):
        if points % self._step != 0:
            raise UnprocessableError(
                f"points must be a multiple of {self._step}",
                {"points": points, "multiple_of": self._step}
            )


class RedemptionPolicy:
    """Composes rules. Adding a new rule needs no change here (open/closed principle)."""

    def __init__(self, rules: List[RedemptionRule]):
        self._rules = list(rules)

    def validate(self, points: int) -> None:
        for rule in self._rules:
            rule.check(points)
