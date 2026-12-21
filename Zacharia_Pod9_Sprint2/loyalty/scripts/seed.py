"""Deterministic sample data seeder (TDD Section 20: seed 42, 1,000 members, 5 campaigns, 20 coupons)."""

from __future__ import annotations

import argparse
from datetime import date, datetime, timedelta, timezone
from decimal import Decimal
import hashlib
from pathlib import Path
import random
import sys
from uuid import uuid4

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from app import create_app
from app.extensions import db
from app.models import Campaign, Coupon, CouponRedemption, Member, PointsLedger


def seed_database(*, reset: bool = False) -> dict[str, int]:
    """Populate 1,000 members, 5 campaigns, 20 coupons, and sample ledger entries (seed=42)."""
    rng = random.Random(42)
    today = date.today()
    now = datetime.now(timezone.utc)

    if reset:
        db.session.query(CouponRedemption).delete()
        db.session.query(PointsLedger).delete()
        db.session.query(Coupon).delete()
        db.session.query(Campaign).delete()
        db.session.query(Member).delete()
        db.session.commit()

    if db.session.query(Campaign).count() > 0 or db.session.query(Member).count() > 0:
        return {
            "members": db.session.query(Member).count(),
            "campaigns": db.session.query(Campaign).count(),
            "coupons": db.session.query(Coupon).count(),
            "ledger_entries": db.session.query(PointsLedger).count(),
        }

    # 1. 5 campaigns with budgets from 50,000 to 500,000 INR
    budgets = [50000, 100000, 200000, 350000, 500000]
    campaigns: list[Campaign] = []
    for idx, budget in enumerate(budgets, start=1):
        c = Campaign(
            campaign_id=f"CAMP-2026-0{idx}",
            budget_inr=Decimal(str(budget)),
            alert_threshold_pct=80,
            start_date=today - timedelta(days=15),
            end_date=today + timedelta(days=60),
        )
        campaigns.append(c)
    db.session.add_all(campaigns)
    db.session.flush()

    # 2. 20 coupons: 8 percent_off, 6 fixed_off, 6 buy_x_get_y
    coupons: list[Coupon] = []
    for i in range(1, 9):
        coupons.append(
            Coupon(
                code=f"SEEDPCT{i:02d}",
                type="percent_off",
                value=Decimal(str(rng.choice([5, 10, 15, 20, 25, 30]))),
                valid_from=today - timedelta(days=5),
                valid_to=today + timedelta(days=45),
                max_total_uses=500,
                per_customer_limit=1,
                stackable=(i % 4 == 0),
                campaign_id=campaigns[(i - 1) % 5].campaign_id,
            )
        )
    for i in range(1, 7):
        coupons.append(
            Coupon(
                code=f"SEEDFIX{i:02d}",
                type="fixed_off",
                value=Decimal(str(rng.choice([50, 100, 150, 200]))),
                valid_from=today - timedelta(days=5),
                valid_to=today + timedelta(days=45),
                max_total_uses=250,
                per_customer_limit=1,
                stackable=(i % 3 == 0),
                campaign_id=campaigns[(i - 1) % 5].campaign_id,
            )
        )
    for i in range(1, 7):
        coupons.append(
            Coupon(
                code=f"SEEDBXY{i:02d}",
                type="buy_x_get_y",
                value=Decimal("1.00"),
                valid_from=today - timedelta(days=5),
                valid_to=today + timedelta(days=45),
                max_total_uses=300,
                per_customer_limit=2,
                stackable=True,
                campaign_id=campaigns[(i - 1) % 5].campaign_id,
            )
        )
    db.session.add_all(coupons)

    # 3. 1,000 members with random point histories
    members: list[Member] = []
    ledger_rows: list[PointsLedger] = []
    for idx in range(1, 1001):
        mobile_hash = hashlib.sha256(f"+9198{idx:08d}".encode("utf-8")).hexdigest()
        member_id = str(uuid4())
        earned_pts = rng.randint(50, 2500)
        tier = "Platinum" if earned_pts >= 20000 else ("Gold" if earned_pts >= 5000 else "Silver")
        members.append(
            Member(
                member_id=member_id,
                mobile_hash=mobile_hash,
                email_hash=None,
                tier=tier,
                created_at=now - timedelta(days=rng.randint(1, 300)),
            )
        )
        ledger_rows.append(
            PointsLedger(
                entry_id=str(uuid4()),
                member_id=member_id,
                entry_type="earn",
                points=earned_pts,
                source_ref=f"SEED-TXN-{idx:04d}",
                campaign_id=campaigns[idx % 5].campaign_id if idx % 3 == 0 else None,
                created_at=now - timedelta(days=rng.randint(1, 200)),
                expires_at=today + timedelta(days=rng.randint(30, 365)),
            )
        )
        if earned_pts >= 400 and idx % 4 == 0:
            ledger_rows.append(
                PointsLedger(
                    entry_id=str(uuid4()),
                    member_id=member_id,
                    entry_type="redeem",
                    points=-200,
                    source_ref=f"SEED-RED-{idx:04d}",
                    created_at=now,
                )
            )

    db.session.bulk_save_objects(members)
    db.session.bulk_save_objects(ledger_rows)
    db.session.commit()

    return {
        "members": len(members),
        "campaigns": len(campaigns),
        "coupons": len(coupons),
        "ledger_entries": len(ledger_rows),
    }


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Seed loyalty database with TDD sample data.")
    parser.add_argument("--reset", action="store_true", help="Clear existing rows before seeding.")
    args = parser.parse_args()

    app = create_app()
    with app.app_context():
        counts = seed_database(reset=args.reset)
        print("Seed summary:", counts)
