"""Creates the member, campaign and coupon used by the T-08 load test. Safe to run twice."""
import hashlib
from datetime import date, timedelta

from app import create_app
from app.extensions import db
from app.models import Campaign, Coupon, Member

MEMBER_ID = "22222222-2222-2222-2222-222222222222"

app = create_app()
with app.app_context():
    today = date.today()
    if db.session.get(Member, MEMBER_ID) is None:
        db.session.add(Member(member_id=MEMBER_ID,
                              mobile_hash=hashlib.sha256(b"9000000001").hexdigest()))
    if db.session.get(Campaign, "LOAD-CMP") is None:
        db.session.add(Campaign(campaign_id="LOAD-CMP", budget_inr=10_000_000,
                                start_date=today - timedelta(days=30),
                                end_date=today + timedelta(days=330)))
    db.session.flush()
    if db.session.get(Coupon, "LOAD10") is None:
        db.session.add(Coupon(code="LOAD10", type="percent_off", value=10,
                              valid_from=today - timedelta(days=30),
                              valid_to=today + timedelta(days=330),
                              max_total_uses=1_000_000_000, campaign_id="LOAD-CMP"))
    db.session.commit()
    print("load-test data ready")