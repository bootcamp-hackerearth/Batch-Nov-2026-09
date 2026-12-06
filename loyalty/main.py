"""
main.py - CLI demo for RET-CP-03  Loyalty programme & coupon redemption.

Place this file in the loyalty/ folder (next to config.py, domain/, models/):

    cd loyalty
    python main.py

Each menu option calls ONE pure function so every feature can be shown
separately.  Session data (ledger, coupons, ...) lives in memory.
Needs Python 3.10+ (match/case).
"""
import os
import sys
from datetime import date, datetime, timedelta
from decimal import Decimal, InvalidOperation

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from config import DEFAULT_TIER
from domain.coupons import (
    calculate_coupon_discount,
    check_stacking,
    get_subtotal,
    record_coupon_redemption,
    validate_coupon,
)
from domain.earn import calculate_earn_points, record_earn
from domain.errors import LoyaltyError
from domain.expiry import create_expiry_entries
from domain.ledger import (
    get_available_points,
    get_expiring_points,
    get_ledger_balance,
)
from domain.liability import (
    calculate_budget_usage,
    calculate_campaign_liability,
    calculate_coupon_liability,
    calculate_points_liability,
    unvalued_coupon_codes,
)
from domain.redeem import redeem_points, redeem_points_with_summary
from domain.rules import calculate_redemption_value
from domain.tiers import (
    calculate_member_tier,
    calculate_tier,
    get_qualifying_points,
)
from models.campaign import Campaign
from models.coupon import Coupon
from models.coupon_redemption import CouponRedemption
from models.member import LoyaltyMember
from models.points_ledger import PointsLedger

# --------------------------------------------------------------------------
# In-memory session state
# --------------------------------------------------------------------------
LEDGER, COUPONS, REDEMPTIONS = [], [], []
MEMBERS, CAMPAIGNS = {}, {}
DEFAULT_MEMBER, DEFAULT_CAMPAIGN = "M001", "CAMP1"


def reset_state():
    for store in (LEDGER, COUPONS, REDEMPTIONS, MEMBERS, CAMPAIGNS):
        store.clear()


# --------------------------------------------------------------------------
# Input / output helpers
# --------------------------------------------------------------------------
def line(char="-", n=66):
    print(char * n)


def title(text):
    print()
    line("=")
    print(text)
    line("=")


def ask(prompt, default=None):
    suffix = f" [{default}]" if default not in (None, "") else ""
    value = input(f"{prompt}{suffix}: ").strip()
    return value if value else (default if default is not None else "")


def ask_int(prompt, default=None):
    while True:
        try:
            return int(ask(prompt, default))
        except (TypeError, ValueError):
            print("  Please enter a whole number.")


def ask_decimal(prompt, default=None):
    while True:
        try:
            return Decimal(str(ask(prompt, default)))
        except (InvalidOperation, ValueError):
            print("  Please enter a number.")


def ask_yes_no(prompt, default="n"):
    return ask(f"{prompt} (y/n)", default).lower().startswith("y")


def ask_date(prompt, default_date):
    while True:
        try:
            return date.fromisoformat(ask(f"{prompt} (YYYY-MM-DD)", default_date.isoformat()))
        except ValueError:
            print("  Use the format YYYY-MM-DD.")


def get_member(member_id):
    if member_id not in MEMBERS:
        MEMBERS[member_id] = LoyaltyMember(member_id=member_id)
    return MEMBERS[member_id]


def ask_member():
    member_id = ask("Member ID", DEFAULT_MEMBER)
    get_member(member_id)
    return member_id


def ask_now(prompt="Simulate today as: days from now (0 = today, 366 = a year later)"):
    return datetime.now() + timedelta(days=ask_int(prompt, 0))


def parse_cart(text):
    """'100x2, 50x1' -> [{'unit_price': 100, 'qty': 2}, {'unit_price': 50, 'qty': 1}]"""
    items = []
    for chunk in text.split(","):
        chunk = chunk.strip().lower()
        if chunk:
            price, _, qty = chunk.partition("x")
            items.append({"unit_price": price.strip(), "qty": int(qty.strip() or "1")})
    return items


def ask_cart(default="100x2, 50x1"):
    while True:
        try:
            return parse_cart(ask("Cart as price x qty, comma separated", default))
        except ValueError:
            print("  Format example: 100x2, 50x1")


def short(value):
    return str(value)[:8]


def find_coupon(code):
    return next((c for c in COUPONS if c.code == code), None)


def coupon_label(c):
    value = c.value if not isinstance(c.value, dict) else f"buy {c.value['buy']} get {c.value['get']}"
    return (f"{c.code:<8} {c.type:<12} value={value!s:<12} {c.valid_from}..{c.valid_to} "
            f"max_uses={c.max_total_uses} per_cust={c.per_customer_limit} "
            f"stackable={c.stackable} campaign={c.campaign_id}")


def show_balances(member_id, now=None):
    print(f"Available balance (usable)   : {get_available_points(LEDGER, member_id, now)}")
    print(f"Ledger balance (sum entries) : {get_ledger_balance(LEDGER, member_id)}")


def add_earn(member_id, grand_total, tax, days_ago=0, campaign_id=None, source_ref=None):
    """F-01: use record_earn and append the entry to the session ledger."""
    result = record_earn(
        LEDGER, member_id, grand_total, tax,
        source_ref=source_ref or f"TXN-{len(LEDGER) + 1:03d}",
        campaign_id=campaign_id,
        created_at=datetime.now() - timedelta(days=days_ago),
    )
    if result["created"]:
        LEDGER.append(result["entry"])
    return result


# --------------------------------------------------------------------------
# Menu actions - one per feature
# --------------------------------------------------------------------------
def action_earn():
    title("F-01 / R-01  Earn points   (domain/earn.py)")
    member_id = ask_member()
    grand_total = ask_decimal("Grand total (INR, after discounts & coupons)", 1250)
    tax = ask_decimal("Tax included (INR)", 0)
    days_ago = ask_int("Purchase happened how many days ago (0 = today)", 0)
    campaign = ask("Campaign ID (blank = none)", "") or None
    source_ref = ask("Transaction reference", f"TXN-{len(LEDGER) + 1:03d}")
    result = add_earn(member_id, grand_total, tax, days_ago, campaign, source_ref)
    print(f"Net amount     : {grand_total - tax}")
    print(f"Points earned  : {result['points_earned']}")
    if result["entry"] is None:
        print("0 points - nothing added to the ledger.")
    elif not result["created"]:
        print("Already recorded for this reference (idempotent, API would return 200).")
    else:
        print(f"Expires at     : {result['entry'].expires_at:%Y-%m-%d %H:%M}  (earn date + 365 days)")
    show_balances(member_id)


def action_redeem():
    title("F-02 / R-02 / R-03  Redeem points - FIFO   (domain/redeem.py)")
    member_id = ask_member()
    show_balances(member_id)
    points = ask_int("Points to redeem (min 200, multiples of 50)", 200)
    source_ref = ask("Transaction reference (one redemption per transaction)", f"RED-{len(LEDGER) + 1:03d}")
    try:
        result = redeem_points_with_summary(LEDGER, member_id, points, source_ref=source_ref)
    except LoyaltyError as err:
        print(f"REJECTED ({err.status_code}): {err}")
        return
    LEDGER.append(result["entry"])
    print(f"Redeemed       : {result['points_redeemed']} points")
    print(f"INR value      : {result['inr_value']}   (1 point = 0.25 INR)")
    print("FIFO consumed  :")
    for part in result["fifo"]:
        print(f"   {part['points_taken']:>5} pts from earn {short(part['earn_entry_id'])} "
              f"({part['earned_at']:%Y-%m-%d})")
    print(f"New balance    : {result['balance']}")


def action_view():
    title("Ledger / coupons / redemptions")
    if not LEDGER:
        print("Ledger is empty.")
    else:
        print(f"{'entry':<9}{'member':<7}{'type':<8}{'points':>7}  {'campaign':<8} {'created':<17} expires")
        for e in sorted(LEDGER, key=lambda x: x.created_at):
            exp = e.expires_at.strftime("%Y-%m-%d") if e.expires_at else "-"
            print(f"{short(e.entry_id):<9}{str(e.member_id):<7}{e.entry_type:<8}{e.points:>7}  "
                  f"{str(e.campaign_id or '-'):<8} {e.created_at:%Y-%m-%d %H:%M}  {exp}")
        for member_id in sorted({str(e.member_id) for e in LEDGER}):
            print(f"{member_id}: available={get_available_points(LEDGER, member_id)}  "
                  f"ledger sum={get_ledger_balance(LEDGER, member_id)}  "
                  f"expiring in 30 days={get_expiring_points(LEDGER, member_id)}")
    line()
    print("Coupons:")
    for c in COUPONS:
        print("  " + coupon_label(c))
    if not COUPONS:
        print("  (none)")
    print("Coupon redemptions:")
    for r in REDEMPTIONS:
        print(f"  {r.code} member={r.member_id} txn={r.txn_id} value_applied={r.value_applied}")
    if not REDEMPTIONS:
        print("  (none)")


def action_tier():
    title("F-03 / R-04  Tiers   (domain/tiers.py)")
    mode = ask("1 = from member's ledger (earned in last 12 months)   2 = enter points directly", "1")
    try:
        match mode:
            case "2":
                points = ask_decimal("Points earned in last 12 months", 5000)
                print(f"Tier: {calculate_tier(points)}")
            case _:
                member_id = ask_member()
                now = ask_now()
                print(f"Points earned in last 12 months: {get_qualifying_points(LEDGER, member_id, now)}")
                print(f"Tier: {calculate_member_tier(get_member(member_id), LEDGER, now)}  "
                      f"(default {DEFAULT_TIER}; Gold >= 5000, Platinum >= 20000)")
    except LoyaltyError as err:
        print(f"REJECTED ({err.status_code}): {err}")


def prompt_coupon():
    code = ask("Coupon code").strip()
    match ask("Type  1 = percent_off   2 = fixed_off   3 = buy_x_get_y", "1"):
        case "2":
            kind, value = "fixed_off", ask_decimal("Fixed discount (INR)", 50)
        case "3":
            kind, value = "buy_x_get_y", {"buy": ask_int("Buy X units", 1), "get": ask_int("Get Y free", 1)}
        case _:
            kind, value = "percent_off", ask_decimal("Percent (1 to 50)", 10)
    today = date.today()
    valid_from = ask_date("valid_from", today - timedelta(days=10))
    valid_to = ask_date("valid_to", today + timedelta(days=30))
    max_raw = ask("max_total_uses (blank = unlimited)", "")
    coupon = Coupon(
        code=code, type=kind, value=value, valid_from=valid_from, valid_to=valid_to,
        max_total_uses=int(max_raw) if max_raw else None,
        per_customer_limit=ask_int("per_customer_limit", 1),
        stackable=ask_yes_no("stackable?", "n"),
        campaign_id=ask("campaign_id (blank = none)", "") or None,
    )
    COUPONS.append(coupon)
    return coupon


def pick_coupon():
    if COUPONS:
        print("Existing coupons:")
        for c in COUPONS:
            print("  " + coupon_label(c))
        coupon = find_coupon(ask("Coupon code to use (anything else creates a new one)", COUPONS[0].code))
        if coupon:
            return coupon
    print("Creating a new coupon:")
    return prompt_coupon()


def action_coupon_discount():
    title("F-04  Coupon types & discount   (domain/coupons.py)")
    coupon = pick_coupon()
    cart = ask_cart()
    try:
        subtotal = get_subtotal(cart)
        discount = calculate_coupon_discount(coupon, cart)
    except LoyaltyError as err:
        print(f"REJECTED ({err.status_code}): {err}")
        return
    print(f"Subtotal : {subtotal}")
    print(f"Discount : {discount}   ({coupon.type})")
    print(f"Payable  : {subtotal - discount}")


def action_stacking():
    title("F-05 / R-05  Stacking rules   (domain/coupons.py)")
    if not COUPONS:
        print("No coupons yet - load sample data (11) or create one in option 5.")
        return
    for c in COUPONS:
        print("  " + coupon_label(c))
    codes = ask("Coupon codes on the basket, comma separated", ",".join(c.code for c in COUPONS[:2]))
    chosen = [find_coupon(x.strip()) for x in codes.split(",") if x.strip()]
    if any(c is None for c in chosen):
        print("  One of those coupons does not exist.")
        return
    points_redemptions = ask_int("Number of points redemptions on this transaction", 0)
    detail = check_stacking(chosen, points_redemptions)
    print("ACCEPTED: this combination is allowed." if detail is None
          else f"REJECTED (422): stacking not allowed - {detail}")


def action_validate_coupon():
    title("F-06 / R-06  Coupon validation   (domain/coupons.py)")
    if not COUPONS:
        print("No coupons yet - load sample data (11) or create one in option 5.")
        return
    for c in COUPONS:
        print("  " + coupon_label(c))
    code = ask("Coupon code to validate", COUPONS[0].code)
    member_id = ask_member()
    cart = ask_cart()
    applied = [find_coupon(x.strip()) for x in
               ask("Other coupons already on basket (comma separated, blank = none)", "").split(",") if x.strip()]
    if any(c is None for c in applied):
        print("  One of the applied coupons does not exist.")
        return
    minimum_basket = ask_decimal("Minimum basket (INR)", 0)
    points_redemptions = ask_int("Points redemptions on this transaction", 0)
    now = ask_now("Simulate today as: days from now")
    try:
        result = validate_coupon(code, COUPONS, REDEMPTIONS, member_id, cart, now=now,
                                 applied_coupons=applied, minimum_basket=minimum_basket,
                                 points_redemptions=points_redemptions)
    except LoyaltyError as err:
        print(f"REJECTED ({err.status_code}): {err}")
        return
    print(f"valid={result['valid']}  discount_inr={result['discount_inr']}  reason={result['reason']}"
          + (f"  ({result['detail']})" if result["detail"] else ""))
    if result["valid"] and ask_yes_no("Record this redemption (a second use is then blocked)?", "y"):
        try:
            row = record_coupon_redemption(find_coupon(code), REDEMPTIONS, member_id,
                                           f"TXN-{len(REDEMPTIONS) + 1:03d}", result["discount_inr"])
        except LoyaltyError as err:
            print(f"CONFLICT ({err.status_code}): {err}")
            return
        REDEMPTIONS.append(row)
        print("Redemption recorded - validate the same coupon again to see 'limit reached'.")


def action_expiry():
    title("F-07 / R-03  Expiry job   (domain/expiry.py)")
    now = ask_now()
    entries = create_expiry_entries(LEDGER, now)
    if not entries:
        print("No expired points found - nothing to expire.")
        return
    for e in entries:
        print(f"expire entry: member={e.member_id} points={e.points} for earn {short(e.source_ref)}")
    LEDGER.extend(entries)
    for member_id in sorted({str(e.member_id) for e in entries}):
        show_balances(member_id, now)
    print(f"Running the job again creates {len(create_expiry_entries(LEDGER, now))} new entries (idempotent).")


def action_liability():
    title("F-08 / R-07  Liability & budget alert   (domain/liability.py)")
    campaign_id = ask("Campaign ID", DEFAULT_CAMPAIGN)
    if campaign_id not in CAMPAIGNS:
        CAMPAIGNS[campaign_id] = Campaign(
            campaign_id=campaign_id,
            budget_inr=ask_decimal("New campaign - budget_inr", 100000),
            alert_threshold_pct=ask_int("alert_threshold_pct", 80),
        )
    campaign = CAMPAIGNS[campaign_id]
    now = ask_now()
    try:
        points_liab = calculate_points_liability(campaign_id, LEDGER, now)
        coupon_liab = calculate_coupon_liability(campaign_id, COUPONS, REDEMPTIONS, now)
        total = calculate_campaign_liability(campaign_id, LEDGER, COUPONS, REDEMPTIONS, now)
        usage = calculate_budget_usage(total, campaign)
    except LoyaltyError as err:
        print(f"ERROR ({err.status_code}): {err}")
        return
    print(f"Points liability  : {points_liab}   (unredeemed points x 0.25)")
    print(f"Coupon liability  : {coupon_liab}   (issued but unredeemed, fixed_off face value)")
    skipped = unvalued_coupon_codes(campaign_id, COUPONS)
    if skipped:
        print(f"  note: no fixed value for {', '.join(skipped)} - counted as 0")
    print(f"Total liability   : {total}")
    print(f"Budget            : {usage['budget_inr']}")
    print(f"Budget used       : {usage['percent_used']:.2f}%   (alert at {campaign.alert_threshold_pct}%)")
    print(f"ALERT             : {usage['alert']}")


def action_load_sample():
    title("Load sample data")
    reset_state()
    get_member(DEFAULT_MEMBER)
    add_earn(DEFAULT_MEMBER, 62500, 2500, 200, DEFAULT_CAMPAIGN, "TXN-A")   # 600 pts
    add_earn(DEFAULT_MEMBER, 31000, 1000, 30, DEFAULT_CAMPAIGN, "TXN-B")    # 300 pts
    add_earn(DEFAULT_MEMBER, 10000, 0, 400, DEFAULT_CAMPAIGN, "TXN-C")      # 100 pts, past 365 days
    today = date.today()
    start, end = today - timedelta(days=10), today + timedelta(days=60)
    COUPONS.extend([
        Coupon("SAVE10", "percent_off", Decimal("10"), start, end, max_total_uses=100),
        Coupon("FLAT50", "fixed_off", Decimal("50"), start, end, max_total_uses=10, campaign_id=DEFAULT_CAMPAIGN),
        Coupon("BOGO", "buy_x_get_y", {"buy": 1, "get": 1}, start, end, stackable=True),
        Coupon("EXTRA5", "fixed_off", Decimal("5"), start, end, stackable=True),
    ])
    CAMPAIGNS[DEFAULT_CAMPAIGN] = Campaign(DEFAULT_CAMPAIGN, budget_inr=Decimal("1000"), alert_threshold_pct=80)
    print("Member M001: earns of 600, 300 and 100 points (the 100 is 400 days old, not yet expired in the ledger).")
    print("Coupons: SAVE10, FLAT50 (10 issued, CAMP1), BOGO, EXTRA5.   Campaign CAMP1: budget 1000 INR.")
    show_balances(DEFAULT_MEMBER)


# --------------------------------------------------------------------------
# Acceptance scenarios T-01..T-07 and checks for the fixed inconsistencies
# --------------------------------------------------------------------------
T0 = datetime(2026, 1, 1, 10)
TODAY = date(2026, 6, 1)
CART = [{"unit_price": 100, "qty": 1}]


def _earn(points, at=T0, campaign=None, expires="auto"):
    expires_at = T0 + timedelta(days=365) if expires == "auto" else expires
    return PointsLedger(member_id="M", entry_type="earn", points=points, created_at=at,
                        expires_at=expires_at, campaign_id=campaign)


def _coupon(code="C", kind="percent_off", value=10, stackable=False, **kw):
    return Coupon(code=code, type=kind, value=value, valid_from=date(2026, 1, 1),
                  valid_to=date(2026, 12, 31), stackable=stackable, **kw)


def t01():
    points = calculate_earn_points(1250, 0)
    return points == 12, f"points_earned = {points} (expected 12)"


def t02():
    r = redeem_points_with_summary([_earn(500)], "M", 200, now=T0 + timedelta(days=1))
    return r["inr_value"] == Decimal("50.00") and r["balance"] == 300, \
        f"inr_value = {r['inr_value']}, balance = {r['balance']} (expected 50.00 / 300)"


def t03():
    ledger, now = [_earn(300)], T0 + timedelta(days=1)
    ledger.append(redeem_points(ledger, "M", 200, now))
    try:
        redeem_points(ledger, "M", 200, now)
        return False, "second redemption was accepted"
    except LoyaltyError as err:
        ok = err.status_code == 409 and get_available_points(ledger, "M", now) == 100
        return ok, f"first ok (balance 100); second -> {err.status_code} {err}   [sequential simulation of the race]"


def t04():
    used = [CouponRedemption(code="C", member_id="M", txn_id="T1")]
    r = validate_coupon("C", [_coupon()], used, "M", CART, now=TODAY)
    return (not r["valid"]) and r["reason"] == "limit reached", f"valid={r['valid']}, reason='{r['reason']}'"


def t05():
    r = validate_coupon("B", [_coupon("B")], [], "M", CART, now=TODAY, applied_coupons=[_coupon("A")])
    return (not r["valid"]) and r["reason"] == "stacking not allowed", \
        f"valid={r['valid']}, reason='{r['reason']}' ({r['detail']})"


def t06():
    ledger, now = [_earn(100)], T0 + timedelta(days=366)
    entries = create_expiry_entries(ledger, now)
    ledger.extend(entries)
    balance = get_ledger_balance(ledger, "M")
    return balance == 0 and [e.points for e in entries] == [-100], \
        f"balance = {balance}, expire entries = {[e.points for e in entries]} (expected 0 / [-100])"


def t07():
    u = calculate_budget_usage(80000, Campaign(budget_inr=100000))
    return u["alert"] is True, f"alert = {u['alert']} at {u['percent_used']}% (expected True)"


def f1():
    ledger, now = [_earn(300, expires=None)], T0 + timedelta(days=400)
    expired = [e.points for e in create_expiry_entries(ledger, now)]
    try:
        redeem_points(ledger, "M", 200, now)
        return False, "expired points could still be redeemed"
    except LoyaltyError:
        return expired == [-300], f"expiry job expires {expired}; redeem of expired points rejected"


def f2():
    ledger = [_earn(300, campaign="C"), PointsLedger(member_id="M", entry_type="reverse", points=-300,
                                                       created_at=T0 + timedelta(days=10))]
    expiry = create_expiry_entries(ledger, T0 + timedelta(days=366))
    liability = calculate_points_liability("C", ledger, T0 + timedelta(days=20))
    return expiry == [] and liability == 0, f"expire entries = {len(expiry)}, liability of reversed points = {liability}"


def f3():
    try:
        calculate_coupon_discount(_coupon(value=Decimal("0.5")), CART)
        return False, "0.5% was accepted"
    except LoyaltyError as err:
        return True, f"0.5% rejected: {err}"


def f4():
    reasons = {
        "expired": validate_coupon("C", [_coupon()], [], "M", CART, now=date(2027, 1, 1))["reason"],
        "exhausted": validate_coupon("C", [_coupon(max_total_uses=1)],
                                     [CouponRedemption(code="C", member_id="Z", txn_id="T")], "M", CART, now=TODAY)["reason"],
        "limit reached": validate_coupon("C", [_coupon()], [CouponRedemption(code="C", member_id="M", txn_id="T")],
                                         "M", CART, now=TODAY)["reason"],
    }
    return all(k == v for k, v in reasons.items()), f"reasons = {list(reasons.values())}"


def f5():
    bogo = _coupon(kind="buy_x_get_y", value={"buy": 1, "get": 1})
    cart = [{"unit_price": 10, "qty": 1}, {"unit_price": 20, "qty": 1}, {"unit_price": 100, "qty": 4}]
    discount = calculate_coupon_discount(bogo, cart)
    return discount == Decimal("30.00"), f"discount = {discount} (cheapest 10 x 3 free units)"


def f6():
    c = _coupon(kind="fixed_off", value=100, max_total_uses=1, campaign_id="K")
    used = [CouponRedemption(code="C", member_id="M", txn_id="T", value_applied=40)]
    liability = calculate_coupon_liability("K", [c], used, now=TODAY)
    return liability == 0, f"liability after the single use (applied 40 of 100) = {liability}"


def f7():
    total = calculate_campaign_liability("K", [], [_coupon("P", campaign_id="K"),
                                                   _coupon("F", kind="fixed_off", value=50, max_total_uses=2, campaign_id="K")],
                                         [], now=TODAY)
    return total == 100, f"campaign with percent_off + fixed_off coupons -> liability {total} (no crash)"


SCENARIOS = [
    ("T-01 Earn points       (F-01)", t01), ("T-02 Redeem            (F-02)", t02),
    ("T-03 Concurrent redeem (F-02)", t03), ("T-04 Coupon reuse      (F-06)", t04),
    ("T-05 Stacking          (F-05)", t05), ("T-06 Expiry day 366    (F-07)", t06),
    ("T-07 Alert threshold   (F-08)", t07),
]
FIX_CHECKS = [
    ("Fix 1  expires_at=None handled the same everywhere", f1),
    ("Fix 2  reverse entries respected by expiry/liability", f2),
    ("Fix 3  percent_off must be 1..50", f3),
    ("Fix 4  rejection reasons match the TDD", f4),
    ("Fix 5  buy_x_get_y = cheapest price x free units", f5),
    ("Fix 6  coupon liability released by use", f6),
    ("Fix 7  other coupon types do not crash liability", f7),
]


def run_group(heading, items):
    title(heading)
    passed = 0
    for name, func in items:
        try:
            ok, detail = func()
        except Exception as err:   # keep the demo going if one check breaks
            ok, detail = False, f"crashed: {type(err).__name__}: {err}"
        passed += ok
        print(f"[{'PASS' if ok else 'FAIL'}] {name}\n       {detail}")
    line()
    print(f"{passed}/{len(items)} passed.")


# --------------------------------------------------------------------------
# Menu
# --------------------------------------------------------------------------
MENU = """
==================== RET-CP-03  Loyalty & Coupons ====================
  1  F-01  Earn points
  2  F-02  Redeem points (FIFO)
  3        View ledger, balances, coupons
  4  F-03  Tier calculation
  5  F-04  Coupon discount (percent / fixed / buy X get Y)
  6  F-05  Stacking rules
  7  F-06  Coupon validation (and record redemption)
  8  F-07  Expiry job
  9  F-08  Liability & budget alert
 10        Run acceptance scenarios T-01 .. T-07
 11        Load sample data
 12        Reset all data
 13        Show the fixed inconsistencies (checks)
  0        Exit
======================================================================"""


def main():
    while True:
        print(MENU)
        try:
            choice = input("Choose an option: ").strip()
            match choice:
                case "1":
                    action_earn()
                case "2":
                    action_redeem()
                case "3":
                    action_view()
                case "4":
                    action_tier()
                case "5":
                    action_coupon_discount()
                case "6":
                    action_stacking()
                case "7":
                    action_validate_coupon()
                case "8":
                    action_expiry()
                case "9":
                    action_liability()
                case "10":
                    run_group("Acceptance scenarios T-01 .. T-07", SCENARIOS)
                case "11":
                    action_load_sample()
                case "12":
                    reset_state()
                    print("All data cleared.")
                case "13":
                    run_group("Fixed inconsistencies", FIX_CHECKS)
                case "0":
                    print("Bye!")
                    break
                case _:
                    print("Invalid option - choose a number from the menu.")
        except (KeyboardInterrupt, EOFError):
            print("\nBye!")
            break


if __name__ == "__main__":
    main()