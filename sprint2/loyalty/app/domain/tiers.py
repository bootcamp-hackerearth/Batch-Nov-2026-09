from enum import Enum
from typing import Optional, Tuple


class Tier(str, Enum):
    SILVER = "Silver"
    GOLD = "Gold"
    PLATINUM = "Platinum"


class TierPolicy:
    """F-03: tier from the points earned in the last 12 months."""

    def __init__(self, gold_threshold: int, platinum_threshold: int):
        self._ascending = [(Tier.GOLD, gold_threshold), (Tier.PLATINUM, platinum_threshold)]

    def tier_for(self, earned_points: int) -> Tier:
        result = Tier.SILVER                              # default
        for tier, threshold in self._ascending:
            if earned_points >= threshold:                # "5,000 or more"
                result = tier
        return result

    def next_tier(self, earned_points: int) -> Optional[Tuple[Tier, int]]:
        """(next tier, points still needed), or None when already Platinum."""
        for tier, threshold in self._ascending:
            if threshold > earned_points:
                return tier, threshold - earned_points
        return None