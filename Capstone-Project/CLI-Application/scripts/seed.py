"""Generate sample data for RET-CP-03."""

from random import Random
from datetime import datetime, timedelta, timezone
from collections import Counter
from hashlib import sha256
from uuid import uuid5, NAMESPACE_URL

from loyalty.models.member import Member
from loyalty.models.points_ledger import PointsLedger
from loyalty.models.campaign import Campaign
from loyalty.models.coupon import (
    PercentageCoupon,
    FixedCoupon,
    BuyXGetYCoupon
)

from loyalty.domain.tiers import calculate_tier


def generate_members(count=1000, created_at=None):

    for number in range(1, count + 1):

        sample_id = f"seed-member-{number}"

        mobile_hash = sha256(
            sample_id.encode()
        ).hexdigest()

        yield Member(
            member_id=str(
                uuid5(NAMESPACE_URL, sample_id)
            ),
            mobile_hash=mobile_hash,
            email_hash=None,
            created_at=created_at
        )


def generate_campaigns(today):

    budgets = [
        50000,
        100000,
        200000,
        350000,
        500000
    ]

    for number, budget in enumerate(budgets, 1):

        yield Campaign.create(
            campaign_id=f"C{number:03d}",
            budget_inr=budget,
            start_date=today - timedelta(days=180),
            end_date=today + timedelta(days=90)
        )


def generate_coupons(campaigns, today, rng):

    end_date = today + timedelta(days=90)

    for number in range(1, 9):

        yield PercentageCoupon(
            f"SAVE{number:02d}",
            rng.randint(5, 50),
            today,
            end_date,
            1000,
            rng.choice(campaigns).campaign_id
        )

    for number in range(1, 7):

        yield FixedCoupon(
            f"FLAT{number:02d}",
            rng.choice([50, 100, 200, 500]),
            today,
            end_date,
            1000,
            rng.choice(campaigns).campaign_id
        )

    for number in range(1, 7):

        yield BuyXGetYCoupon(
            f"BUYGET{number:02d}",
            rng.randint(2, 4),
            1,
            today,
            end_date,
            1000,
            rng.choice(campaigns).campaign_id,
            stackable=True
        )


def generate_point_history(
    members, campaigns, rng, now
):

    transaction_number = 0

    for member in members:

        total_earned = 0

        for _ in range(rng.randint(3, 10)):

            transaction_number += 1

            points = rng.randint(100, 3000)

            created_at = now - timedelta(
                days=rng.randint(0, 180)
            )

            total_earned += points

            yield PointsLedger.create(
                member_id=member.member_id,
                entry_type="earn",
                points=points,
                source_ref=f"TXN{transaction_number:06d}",
                campaign_id=rng.choice(
                    campaigns
                ).campaign_id,
                created_at=created_at
            )

        member.tier = calculate_tier(total_earned)


def build_seed_data():

    rng = Random(42)

    now = datetime.now(timezone.utc)
    today = now.date()

    members = list(
        generate_members(
            created_at=now - timedelta(days=180)
        )
    )

    campaigns = list(generate_campaigns(today))

    coupons = list(
        generate_coupons(campaigns, today, rng)
    )

    ledger = list(
        generate_point_history(
            members, campaigns, rng, now
        )
    )

    return {
        "members": members,
        "campaigns": campaigns,
        "coupons": coupons,
        "ledger": ledger
    }


def main():

    data = build_seed_data()

    print("===== LOYALTY SEED DATA =====")

    print("Members:", len(data["members"]))
    print("Campaigns:", len(data["campaigns"]))
    print("Coupons:", len(data["coupons"]))
    print("Ledger Entries:", len(data["ledger"]))

    print("\n===== COUPON DISTRIBUTION =====")

    coupon_counts = Counter(
        coupon.type for coupon in data["coupons"]
    )

    for coupon_type, count in coupon_counts.items():
        print(coupon_type, ":", count)

    print("\n===== MEMBERSHIP DISTRIBUTION =====")

    tier_counts = Counter(
        member.tier for member in data["members"]
    )

    for tier, count in tier_counts.items():
        print(tier, ":", count)

    print("\n===== CAMPAIGN BUDGETS =====")

    for campaign in data["campaigns"]:

        print(
            campaign.campaign_id,
            ": Rs.",
            campaign.budget_inr
        )

    print("\nSeed data generated successfully")


if __name__ == "__main__":
    main()