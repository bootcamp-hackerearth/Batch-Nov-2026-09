"""Interactive CLI for the Loyalty Management System using existing domain functions."""

from datetime import date, datetime, timezone
from decimal import Decimal, InvalidOperation
import hashlib
from typing import Callable, Optional
from uuid import UUID, uuid4

from domain.coupons import (
    BasketItem,
    CouponRedemptionError,
    StackingError,
    redeem_coupon,
    validate_coupon,
)
from domain.earn import InvalidEarnAmountError, calculate_net_amount, earn_points
from domain.expiry import create_expiry_entries
from domain.liability import calculate_campaign_liability
from domain.models import Campaign, Coupon, CouponRedemption, Member, PointsLedger
from domain.redeem import (
    InsufficientBalanceError,
    InvalidRedemptionError,
    get_balance,
    redeem_points_fifo,
)
from domain.tiers import calculate_member_tier, points_earned_in_last_12_months


def _sha256(value: str) -> str:
    return hashlib.sha256(value.strip().lower().encode("utf-8")).hexdigest()


def _normalise_mobile(raw: str) -> str:
    cleaned = raw.strip()
    if cleaned.startswith("+91"):
        cleaned = cleaned[3:].strip()
    if not (cleaned.isdigit() and len(cleaned) == 10):
        raise ValueError("Invalid mobile number: enter exactly 10 digits (with optional +91).")
    return cleaned


def _parse_decimal(raw: str, default: Optional[Decimal] = None) -> Decimal:
    text = raw.strip()
    if not text and default is not None:
        return default
    return Decimal(text)


def _parse_date(raw: str, default: date) -> date:
    text = raw.strip()
    if not text:
        return default
    return date.fromisoformat(text)


def _prompt_basket_items(
    input_fn: Callable[[str], str],
    output_fn: Callable[[str], None],
) -> tuple[list[BasketItem], Decimal]:
    count = int(input_fn("Number of distinct items in basket: ").strip())
    if count <= 0:
        raise ValueError("Number of items must be at least 1.")
    items: list[BasketItem] = []
    for i in range(1, count + 1):
        sku_id = input_fn(f"Item {i} SKU ID (default ITEM-{i}): ").strip() or f"ITEM-{i}"
        qty = int(input_fn(f"Item {i} qty: ").strip())
        if qty <= 0:
            raise ValueError("Quantity must be at least 1.")
        unit_price = _parse_decimal(input_fn(f"Item {i} unit price (INR): "))
        if unit_price < 0:
            raise ValueError("Unit price cannot be negative.")
        items.append(BasketItem(sku_id=sku_id, qty=qty, unit_price=unit_price))
    basket_total = sum((item.unit_price * item.qty for item in items), Decimal("0.00"))
    output_fn(f"Calculated basket total: {basket_total} INR")
    return items, basket_total


def _default_campaigns() -> dict[str, Campaign]:
    today = datetime.now(timezone.utc).date()
    return {
        "CAMP-1": Campaign(
            campaign_id="CAMP-1",
            budget_inr=Decimal("100000.00"),
            start_date=date(today.year, 1, 1),
            end_date=date(today.year, 12, 31),
        )
    }



BUY_X_GET_Y_RULES: dict[str, tuple[int, int]] = {
    "B2G1": (2, 1),
}


def _default_coupons() -> dict[str, Coupon]:
    today = datetime.now(timezone.utc).date()
    start = date(today.year, 1, 1)
    end = date(today.year, 12, 31)
    coupons = {
        "SAVE10": Coupon(
            code="SAVE10",
            type="percent_off",
            value=Decimal("10"),
            valid_from=start,
            valid_to=end,
            max_total_uses=100,
            campaign_id="CAMP-1",
        ),
        "FLAT100": Coupon(
            code="FLAT100",
            type="fixed_off",
            value=Decimal("100"),
            valid_from=start,
            valid_to=end,
            max_total_uses=100,
            campaign_id="CAMP-1",
        ),
        "STACK50": Coupon(
            code="STACK50",
            type="fixed_off",
            value=Decimal("50"),
            valid_from=start,
            valid_to=end,
            max_total_uses=100,
            stackable=True,
            campaign_id="CAMP-1",
        ),
    }
    for code, (buy_x, _) in BUY_X_GET_Y_RULES.items():
        coupons[code] = Coupon(
            code=code,
            type="buy_x_get_y",
            value=Decimal(buy_x),
            valid_from=start,
            valid_to=end,
            max_total_uses=100,
            stackable=True,
            campaign_id="CAMP-1",
        )
    return coupons


def _find_member(members: list[Member], identifier: str) -> Optional[Member]:
    key = identifier.strip()
    if not key:
        return None
    try:
        uid = UUID(key)
        for m in members:
            if m.member_id == uid:
                return m
    except ValueError:
        pass
    try:
        mobile_hash = _sha256(_normalise_mobile(key))
    except ValueError:
        return None
    for m in members:
        if m.mobile_hash == mobile_hash:
            return m
    return None


def main(
    input_fn: Callable[[str], str] = input,
    output_fn: Callable[[str], None] = print,
) -> None:
    members: list[Member] = []
    ledger: list[PointsLedger] = []
    campaigns: dict[str, Campaign] = _default_campaigns()
    coupons: dict[str, Coupon] = _default_coupons()
    redemptions: list[CouponRedemption] = []

    def prompt_member() -> Optional[Member]:
        if not members:
            output_fn("No members registered yet. Please register a member first (option 1).")
            ##output_fn("")
            return None
        ident = input_fn("Enter mobile number or member_id: ")
        member = _find_member(members, ident)
        if member is None:
            output_fn("Member not found.")
        return member

    while True:
        output_fn("\n===== LOYALTY MANAGEMENT SYSTEM =====\n\n")
        output_fn("1. Register Member")
        output_fn("2. Earn Points")
        output_fn("3. Redeem Points")
        output_fn("4. View Points Balance")
        output_fn("5. Check Membership Tier")
        output_fn("6. Validate Coupon")
        output_fn("7. Redeem Coupon")
        output_fn("8. Check Points Expiry")
        output_fn("9. View Campaign Liability")
        output_fn("10. Exit")
        output_fn("\n=====================================\n")

        choice = input_fn("Enter your choice: ").strip()

        if choice == "1":
            mobile = input_fn("Mobile number: ").strip()
            if not mobile:
                output_fn("Mobile number is required.")
                continue
            try:
                normalised_mobile = _normalise_mobile(mobile)
            except ValueError as exc:
                output_fn(str(exc))
                continue
            mobile_hash = _sha256(normalised_mobile)
            if any(m.mobile_hash == mobile_hash for m in members):
                output_fn("Member with this mobile number is already registered.")
                continue
            email = input_fn("Email (optional, press Enter to skip): ").strip()
            member = Member(
                mobile_hash=mobile_hash,
                email_hash=_sha256(email) if email else None,
            )
            members.append(member)
            output_fn(f"Registered! member_id: {member.member_id} | tier: {member.tier}")

        elif choice == "2":
            member = prompt_member()
            if not member:
                continue
            source_ref = input_fn("Transaction reference (source_ref): ").strip()
            if not source_ref:
                output_fn("Transaction reference is required.")
                continue
            try:
                grand_total = _parse_decimal(input_fn("Grand total (INR): "))
                tax = _parse_decimal(input_fn("Tax (INR, default 0): "), Decimal("0"))
                discounts = _parse_decimal(input_fn("Discounts (INR, default 0): "), Decimal("0"))
                coupon_amt = _parse_decimal(input_fn("Coupon discount (INR, default 0): "), Decimal("0"))
                net_amount = calculate_net_amount(grand_total, tax=tax, discounts=discounts, coupons=coupon_amt)
                campaign_id = input_fn("Campaign ID (optional, default CAMP-1, '-' for none): ").strip()
                camp = None if campaign_id == "-" else (campaign_id or "CAMP-1")
                res = earn_points(member.member_id, source_ref, net_amount, entries=ledger, campaign_id=camp)
            except (InvalidOperation, InvalidEarnAmountError) as exc:
                output_fn(f"Error: {exc}")
                continue

            if res.already_recorded:
                output_fn(f"Already recorded for {source_ref}. Points: {res.points_earned} | Balance: {res.balance}")
            else:
                if res.earn_entry is not None:
                    ledger.append(res.earn_entry)
                output_fn(f"Earned {res.points_earned} points (net {net_amount} INR) | Balance: {res.balance}")

        elif choice == "3":
            member = prompt_member()
            if not member:
                continue
            source_ref = input_fn("Redemption / transaction reference (source_ref): ").strip()
            if not source_ref:
                output_fn("Reference is required.")
                continue
            try:
                pts = int(input_fn("Points to redeem (min 200, multiple of 50): ").strip())
                res = redeem_points_fifo(member.member_id, pts, source_ref, ledger)
            except (ValueError, InvalidRedemptionError, InsufficientBalanceError) as exc:
                output_fn(f"Error: {exc}")
                continue

            ledger.append(res.redeem_entry)
            output_fn(f"Redeemed {pts} points = {res.inr_value} INR | Remaining balance: {res.balance}")

        elif choice == "4":
            member = prompt_member()
            if not member:
                continue
            balance = get_balance(member.member_id, ledger)
            output_fn(f"Current points balance: {balance}")

        elif choice == "5":
            member = prompt_member()
            if not member:
                continue
            earned_12m = points_earned_in_last_12_months(member.member_id, ledger)
            tier = calculate_member_tier(member, ledger)
            output_fn(f"Membership tier: {tier} (points earned in last 12 months: {earned_12m})")

        elif choice == "6":
            member = prompt_member()
            if not member:
                continue
            output_fn(f"Available coupons: {', '.join(coupons.keys())}")
            code = input_fn("Coupon code: ").strip().upper()
            coupon = coupons.get(code)
            if coupon is None:
                output_fn("Unknown coupon code.")
                continue
            try:
                items: list[BasketItem] = []
                if coupon.type == "buy_x_get_y":
                    items, basket_total = _prompt_basket_items(input_fn, output_fn)
                else:
                    basket_total = _parse_decimal(input_fn("Basket total (INR): "))
                other_raw = input_fn("Other coupon codes on basket (comma-separated, optional): ").strip()
                other_coupons = [
                    coupons[c.strip().upper()]
                    for c in other_raw.split(",")
                    if c.strip() and c.strip().upper() in coupons
                ]
            except (ValueError, InvalidOperation) as exc:
                output_fn(f"Error: {exc}")
                continue

            buy_x, get_y = BUY_X_GET_Y_RULES.get(coupon.code, (None, 1))
            res = validate_coupon(
                coupon,
                member.member_id,
                basket_total,
                items=items,
                other_coupons=other_coupons,
                redemptions=redemptions,
                buy_x=buy_x,
                get_y=get_y,
            )
            if res.valid:
                output_fn(f"Coupon valid! Discount: {res.discount_inr} INR")
            else:
                output_fn(f"Coupon invalid: {res.reason}")

        elif choice == "7":
            member = prompt_member()
            if not member:
                continue
            output_fn(f"Available coupons: {', '.join(coupons.keys())}")
            code = input_fn("Coupon code: ").strip().upper()
            coupon = coupons.get(code)
            if coupon is None:
                output_fn("Unknown coupon code.")
                continue
            txn_raw = input_fn("Transaction UUID (press Enter to generate): ").strip()
            try:
                txn_id = UUID(txn_raw) if txn_raw else uuid4()
                items = []
                if coupon.type == "buy_x_get_y":
                    items, basket_total = _prompt_basket_items(input_fn, output_fn)
                else:
                    basket_total = _parse_decimal(input_fn("Basket total (INR): "))
            except (ValueError, InvalidOperation) as exc:
                output_fn(f"Error: {exc}")
                continue

            buy_x, get_y = BUY_X_GET_Y_RULES.get(coupon.code, (None, 1))
            val = validate_coupon(
                coupon,
                member.member_id,
                basket_total,
                items=items,
                redemptions=redemptions,
                buy_x=buy_x,
                get_y=get_y,
            )
            if not val.valid:
                output_fn(f"Cannot redeem coupon: {val.reason}")
                continue
            try:
                redemption = redeem_coupon(
                    coupon,
                    member.member_id,
                    txn_id,
                    val.discount_inr,
                    redemptions=redemptions,
                    coupons_by_code=coupons,
                )
            except (CouponRedemptionError, StackingError) as exc:
                output_fn(f"Error: {exc}")
                continue

            redemptions.append(redemption)
            output_fn(
                f"Coupon redeemed! redemption_id: {redemption.id} | "
                f"discount: {redemption.value_applied} INR | txn_id: {txn_id}"
            )

        elif choice == "8":
            today = datetime.now(timezone.utc).date()
            try:
                check_date = _parse_date(
                    input_fn(f"Check expiry as of date YYYY-MM-DD (default {today}): "),
                    today,
                )
            except ValueError as exc:
                output_fn(f"Invalid date: {exc}")
                continue

            expired = create_expiry_entries(ledger, as_of_date=check_date)
            if not expired:
                output_fn(f"No unredeemed points expired as of {check_date}.")
            else:
                ledger.extend(expired)
                total_expired = sum(-e.points for e in expired)
                output_fn(f"Expired {total_expired} points across {len(expired)} ledger entry(ies) as of {check_date}.")

        elif choice == "9":
            output_fn(f"Available campaigns: {', '.join(campaigns.keys())}")
            camp_id = input_fn("Campaign ID (default CAMP-1): ").strip() or "CAMP-1"
            campaign = campaigns.get(camp_id)
            if campaign is None:
                output_fn("Unknown campaign.")
                continue
            liab = calculate_campaign_liability(
                campaign,
                entries=ledger,
                coupons=list(coupons.values()),
                redemptions=redemptions,
            )
            output_fn(
                f"Campaign {liab.campaign_id} ({liab.status}) | "
                f"Points: {liab.points_liability_inr} INR | Coupons: {liab.coupon_liability_inr} INR | "
                f"Total Liability: {liab.liability_inr} / {liab.budget_inr} INR "
                f"({liab.percent_used}%) | Alert: {liab.alert}"
            )

        elif choice == "10":
            output_fn("Goodbye!")
            break

        else:
            output_fn("Invalid choice. Please enter a number from 1 to 10.")


if __name__ == "__main__":
    main()
