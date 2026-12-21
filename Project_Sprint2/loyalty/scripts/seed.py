import uuid
import hashlib
from datetime import date, datetime, time, timedelta
from decimal import Decimal
from loyalty import create_app
from loyalty.extensions import db
from loyalty.models import Member, PointsLedger, Coupon, CouponRedemption, Campaign

def stable_id(value):
    return str(uuid.uuid5(uuid.NAMESPACE_DNS, value))

def mobile_hash(value):
    return hashlib.sha256(value.encode()).hexdigest()

def seed_campaigns():
    campaigns = []
    inserted = 0

    for i in range(1, 6):
        campaign_id = f"CAMP{i:03d}"
        campaign = db.session.get(Campaign, campaign_id)

        if campaign is None:
            campaign = Campaign(campaign_id=campaign_id)
            db.session.add(campaign)
            inserted += 1

        campaign.budget_inr = (
            Decimal("15000.00")
            if i == 1
            else Decimal("100000.00")
        )
        campaign.alert_threshold_pct = 80
        campaign.start_date = date.today() - timedelta(days=30)
        campaign.end_date = date.today() + timedelta(days=365)

        campaigns.append(campaign)

    db.session.flush()
    print(f"Campaigns inserted: {inserted}")

    return campaigns

def seed_members():
    members = []
    inserted = 0

    for i in range(1, 21):
        member_id = stable_id(f"member-{i}")

        member = db.session.get(Member, member_id)

        if member is None:
            member = Member(
                member_id=member_id,
                mobile_hash=mobile_hash(f"987650000{i:02d}"),
                email_hash=mobile_hash(f"member{i}@example.com"),
                tier="Silver"
            )

            db.session.add(member)
            inserted += 1

        members.append(member)

    db.session.flush()

    print(f"Members inserted: {inserted}")
    return members


def seed_coupons(campaigns):
    coupons = []
    inserted = 0

    coupon_types = [
        ("percent_off", Decimal("10.00")),
        ("percent_off", Decimal("20.00")),
        ("percent_off", Decimal("15.00")),
        ("percent_off", Decimal("25.00")),
        ("percent_off", Decimal("30.00")),
        ("fixed_off", Decimal("100.26")),
        ("fixed_off", Decimal("200.00")),
        ("fixed_off", Decimal("150.00")),
        ("fixed_off", Decimal("250.00")),
        ("fixed_off", Decimal("300.00")),
        ("buy_x_get_y", Decimal("1.00")),
        ("buy_x_get_y", Decimal("2.00")),
        ("buy_x_get_y", Decimal("3.00")),
        ("buy_x_get_y", Decimal("1.00")),
        ("buy_x_get_y", Decimal("2.00"))
    ]

    for i, (coupon_type, value) in enumerate(coupon_types, start=1):
        code = f"COUPON{i:03d}"

        coupon = db.session.get(Coupon, code)

        if coupon is None:
            coupon = Coupon(code=code)
            db.session.add(coupon)
            inserted += 1

        coupon.type = coupon_type
        coupon.value = value
        coupon.valid_from = date.today() - timedelta(days=30)
        coupon.valid_to = date.today() + timedelta(days=365)
        coupon.max_total_uses = 100
        coupon.per_customer_limit = 1
        coupon.stackable = False
        coupon.campaign_id = campaigns[(i - 1) % len(campaigns)].campaign_id

        coupons.append(coupon)

    db.session.flush()

    print(f"Coupons inserted: {inserted}")
    return coupons

def seed_points_ledger(members, campaigns):
    inserted = 0
    today = date.today()

    for i, member in enumerate(members, start=1):
        campaign = campaigns[(i - 1) % len(campaigns)]

        for j, points in enumerate([500, 600, 700, 800], start=1):
            source_ref = f"SEED_EARN_{i}_{j}"

            earn_date = today - timedelta(days=10 * j)

            # Make the first member's oldest earn transaction
            # 366 days old so its points are eligible for expiry.
            if i == 1 and j == 1:
                earn_date = today - timedelta(days=366)

            expires_date = earn_date + timedelta(days=365)

            entry = PointsLedger.query.filter_by(
                member_id=member.member_id,
                source_ref=source_ref
            ).first()

            if entry is None:
                entry = PointsLedger(
                    entry_id=stable_id(source_ref),
                    member_id=member.member_id,
                    source_ref=source_ref
                )
                db.session.add(entry)
                inserted += 1

            entry.entry_type = "earn"
            entry.points = points
            entry.campaign_id = campaign.campaign_id
            entry.created_at = datetime.combine(
                earn_date,
                time(10, 0)
            )
            entry.expires_at = expires_date

        for j in range(1, 3):
            source_ref = f"SEED_REDEEM_{i}_{j}"

            entry = PointsLedger.query.filter_by(
                member_id=member.member_id,
                source_ref=source_ref
            ).first()

            if entry is None:
                entry = PointsLedger(
                    entry_id=stable_id(source_ref),
                    member_id=member.member_id,
                    source_ref=source_ref
                )
                db.session.add(entry)
                inserted += 1

            entry.entry_type = "redeem"
            entry.points = -200
            entry.campaign_id = None
            entry.created_at = datetime.combine(
                today,
                time(12, j)
            )
            entry.expires_at = None

    db.session.flush()
    print(f"Points ledger entries inserted: {inserted}")

def seed_coupon_redemptions(members, coupons):
    inserted = 0

    for i, coupon in enumerate(coupons, start=1):
        member = members[(i - 1) % len(members)]
        txn_id = stable_id(f"SEED_TXN_{i}")

        exists = CouponRedemption.query.filter_by(
            code=coupon.code,
            txn_id=txn_id
        ).first()

        if exists is None:
            redemption = CouponRedemption(
                id=stable_id(f"SEED_REDEMPTION_{i}"),
                code=coupon.code,
                member_id=member.member_id,
                txn_id=txn_id,
                value_applied=Decimal("100.00")
            )

            db.session.add(redemption)
            inserted += 1

    db.session.flush()

    print(f"Coupon redemptions inserted: {inserted}")


def main():
    app = create_app()

    with app.app_context():
        try:
            campaigns = seed_campaigns()
            members = seed_members()
            coupons = seed_coupons(campaigns)

            seed_points_ledger(members, campaigns)
            seed_coupon_redemptions(members, coupons)

            db.session.commit()

            print("\nSeed completed successfully.")
            print(f"Total campaigns: {Campaign.query.count()}")
            print(f"Total members: {Member.query.count()}")
            print(f"Total coupons: {Coupon.query.count()}")
            print(f"Total ledger entries: {PointsLedger.query.count()}")
            print(f"Total coupon redemptions: {CouponRedemption.query.count()}")

        except Exception:
            db.session.rollback()
            raise

if __name__ == "__main__":
    main()