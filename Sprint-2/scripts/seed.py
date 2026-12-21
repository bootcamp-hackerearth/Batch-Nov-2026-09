
"""Insert a repeatable sample dataset into the loyalty database."""

from datetime import date, timedelta
from decimal import Decimal
from hashlib import sha256
from uuid import NAMESPACE_URL, uuid5

from sqlalchemy import or_

from app import create_app
from extensions import db
from loyalty.models import Member, PointsLedger, Coupon, CouponRedemption, Campaign
from loyalty.models.points_redemption_allocation import PointsRedemptionAllocation


SEED_NAMESPACE = NAMESPACE_URL
TODAY = date.today()


def stable_id(value):
    return str(uuid5(SEED_NAMESPACE, f"loyalty-seed:{value}"))


def mobile_hash(number):
    return sha256(number.encode("utf-8")).hexdigest()


def seed_campaigns():
    campaigns = []

    for number in range(1, 6):
        campaign_id = f"SEED-CAMPAIGN-{number:03d}"
        campaign = db.session.get(Campaign, campaign_id)

        if campaign is None:
            campaign = Campaign(
                campaign_id=campaign_id,
                budget_inr=Decimal("10000.00"),
                alert_threshold_pct=80,
                start_date=TODAY - timedelta(days=30),
                end_date=TODAY + timedelta(days=365)
            )
            db.session.add(campaign)

        campaigns.append(campaign)

    db.session.flush()
    return campaigns


def seed_members():
    members = []

    for number in range(1, 21):
        member_id = stable_id(f"member-{number:03d}")
        member = db.session.get(Member, member_id)

        if member is None:
            sample_mobile = f"900000{number:04d}"
            member = Member(
                member_id=member_id,
                mobile_hash=mobile_hash(sample_mobile),
                email_hash=sha256(
                    f"member{number:03d}@seed.example".encode("utf-8")
                ).hexdigest(),
                tier="Silver"
            )
            db.session.add(member)

        members.append(member)

    db.session.flush()
    return members


def seed_coupons(campaigns):
    coupons = []
    coupon_types = ["percent_off", "fixed_off", "buy_x_get_y"]

    for number in range(1, 16):
        coupon_type = coupon_types[(number - 1) // 5]
        code = f"SEED-{coupon_type.upper()}-{number:02d}"

        coupon = db.session.get(Coupon, code)

        if coupon is None:
            if coupon_type == "percent_off":
                value = Decimal("20.00")
                buy_quantity = None
            elif coupon_type == "fixed_off":
                value = Decimal("150.00")
                buy_quantity = None
            else:
                value = Decimal("1.00")
                buy_quantity = 2

            coupon = Coupon(
                code=code,
                type=coupon_type,
                value=value,
                min_basket_inr=Decimal("500.00"),
                buy_quantity=buy_quantity,
                valid_from=TODAY - timedelta(days=30),
                valid_to=TODAY + timedelta(days=365),
                max_total_uses=100,
                per_customer_limit=2,
                stackable=False,
                campaign_id=campaigns[(number - 1) % 5].campaign_id
            )
            db.session.add(coupon)

        coupons.append(coupon)

    db.session.flush()
    return coupons


def remove_old_seed_points():
    """Remove only the previous seeded points records and their allocations."""
    seed_entries = PointsLedger.query.filter(
        PointsLedger.source_ref.like("SEED-M%")
    ).all()

    seed_entry_ids = [entry.entry_id for entry in seed_entries]

    if seed_entry_ids:
        PointsRedemptionAllocation.query.filter(
            or_(
                PointsRedemptionAllocation.redeem_entry_id.in_(seed_entry_ids),
                PointsRedemptionAllocation.earn_entry_id.in_(seed_entry_ids)
            )
        ).delete(synchronize_session=False)

        PointsLedger.query.filter(
            PointsLedger.source_ref.like("SEED-M%")
        ).delete(synchronize_session=False)

    db.session.flush()


def seed_points_ledger(members, campaigns):
    # Different earning amounts for each member.
    inserted = 0

    for member_number, member in enumerate(members, start=1):
        earning_points = (
            700 + member_number * 40,
            850 + member_number * 35,
            950 + member_number * 30,
            1100 + member_number * 25
        )

        redemption_points = (
            200 + (member_number % 4) * 50,
            250 + (member_number % 5) * 50
        )

        earning_entries = []
        remaining_points = []

        for earn_number, points in enumerate(earning_points, start=1):
            reference = (
                f"SEED-M{member_number:03d}-EARN-{earn_number:02d}"
            )

            entry = PointsLedger(
                entry_id=stable_id(reference),
                member_id=member.member_id,
                entry_type="earn",
                points=points,
                source_ref=reference,
                campaign_id=campaigns[
                    (member_number - 1) % 5
                ].campaign_id,
                expires_at=TODAY + timedelta(days=365)
            )

            db.session.add(entry)
            earning_entries.append(entry)
            remaining_points.append(points)
            inserted += 1

        db.session.flush()

        # Allocate redemptions against the oldest available earning entries.
        for redeem_number, redeem_points in enumerate(
            redemption_points, start=1
        ):
            reference = (
                f"SEED-M{member_number:03d}-REDEEM-{redeem_number:02d}"
            )

            redeem_entry = PointsLedger(
                entry_id=stable_id(reference),
                member_id=member.member_id,
                entry_type="redeem",
                points=-redeem_points,
                source_ref=reference
            )

            db.session.add(redeem_entry)
            db.session.flush()
            inserted += 1

            points_to_allocate = redeem_points

            for earn_index, earn_entry in enumerate(earning_entries):
                if points_to_allocate == 0:
                    break

                available = remaining_points[earn_index]
                allocated = min(available, points_to_allocate)

                if allocated > 0:
                    allocation_reference = (
                        f"allocation-M{member_number:03d}"
                        f"-R{redeem_number:02d}-E{earn_index + 1:02d}"
                    )

                    allocation = PointsRedemptionAllocation(
                        allocation_id=stable_id(allocation_reference),
                        redeem_entry_id=redeem_entry.entry_id,
                        earn_entry_id=earn_entry.entry_id,
                        points_allocated=allocated,
                        points_reversed=0
                    )

                    db.session.add(allocation)
                    remaining_points[earn_index] -= allocated
                    points_to_allocate -= allocated

            if points_to_allocate > 0:
                raise ValueError(
                    f"Insufficient points for member {member_number}"
                )

        total_earned = sum(earning_points)
        member.tier = "Gold" if total_earned >= 5000 else "Silver"

    db.session.flush()
    return inserted


def seed_coupon_redemptions(members, coupons):
    inserted = 0

    for number, coupon in enumerate(coupons, start=1):
        member = members[(number - 1) % len(members)]
        txn_reference = f"SEED-COUPON-TXN-{number:03d}"
        redemption_id = stable_id(f"coupon-redemption-{number:03d}")

        existing = db.session.get(CouponRedemption, redemption_id)

        if existing is None:
            if coupon.type == "percent_off":
                discount = Decimal("200.00")
            elif coupon.type == "fixed_off":
                discount = Decimal("150.00")
            else:
                discount = Decimal("1000.00")

            redemption = CouponRedemption(
                id=redemption_id,
                code=coupon.code,
                member_id=member.member_id,
                txn_id=stable_id(txn_reference),
                value_applied=discount
            )

            db.session.add(redemption)
            inserted += 1

    db.session.flush()
    return inserted


def main():
    app = create_app()

    with app.app_context():
        try:
            campaigns = seed_campaigns()
            members = seed_members()
            coupons = seed_coupons(campaigns)

            # Replace only seeded points data.
            remove_old_seed_points()

            ledger_inserted = seed_points_ledger(members, campaigns)

            coupon_redemptions_inserted = seed_coupon_redemptions(
                members, coupons
            )

            db.session.commit()

            print("Seed data completed successfully.")
            print(f"Members available: {Member.query.count()}")
            print(f"Campaigns available: {Campaign.query.count()}")
            print(f"Coupons available: {Coupon.query.count()}")
            print(
                f"Points ledger records available: "
                f"{PointsLedger.query.count()}"
            )
            print(
                f"Coupon redemption records available: "
                f"{CouponRedemption.query.count()}"
            )
            print(f"New points ledger records inserted: {ledger_inserted}")
            print(
                f"New coupon redemption records inserted: "
                f"{coupon_redemptions_inserted}"
            )
            print(
                f"Points redemption allocations available: "
                f"{PointsRedemptionAllocation.query.count()}"
            )

        except Exception:
            db.session.rollback()
            raise


if __name__ == "__main__":
    main()
