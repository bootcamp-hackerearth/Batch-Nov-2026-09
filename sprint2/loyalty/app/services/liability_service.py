from app.clock import SystemClock
from app.domain.liability import LiabilityAssessor, LiabilityReport
from app.extensions import db
from app.repositories import CampaignRepository, CouponRepository, LedgerRepository

from flask import current_app


class LiabilityService:
    def __init__(self, campaigns, ledger, coupons, assessor, clock):
        self._campaigns = campaigns
        self._ledger = ledger
        self._coupons = coupons
        self._assessor = assessor
        self._clock = clock

    def liability(self, campaign_id: str) -> LiabilityReport:
        campaign = self._campaigns.get(campaign_id)                      # 404 unknown campaign
        now = self._clock.now()
        ledgers = self._ledger.by_member_for_campaign(campaign_id)
        coupon_value = self._coupons.unredeemed_fixed_value(campaign_id, now.date())
        return self._assessor.assess(campaign, ledgers, coupon_value, now)


def build_liability_service() -> LiabilityService:
    return LiabilityService(
        campaigns=CampaignRepository(db.session),
        ledger=LedgerRepository(db.session),
        coupons=CouponRepository(db.session),
        assessor=LiabilityAssessor(current_app.config["POINT_VALUE_INR"]),
        clock=SystemClock(),
    )