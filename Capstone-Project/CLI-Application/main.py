"""RET-CP-03 - Loyalty Programme and Coupon Redemption."""

from datetime import date, datetime, timedelta, timezone
from math import isfinite

from loyalty.config import EXPIRY_DAYS

from loyalty.models.member import Member
from loyalty.models.points_ledger import PointsLedger
from loyalty.models.campaign import Campaign

from loyalty.models.coupon import (
    PercentageCoupon,
    FixedCoupon,
    BuyXGetYCoupon
)

from loyalty.models.coupon_redemption import (
    CouponRedemptionStore
)

from loyalty.exceptions import DuplicateTransactionError

from loyalty.domain.earn import earn_points
from loyalty.domain.redeem import redeem_fifo
from loyalty.domain.tiers import calculate_tier
from loyalty.domain.coupons import check_stacking

from loyalty.jobs.expiry_job import run_expiry_job


# ==========================================
# APPLICATION DATA
# ==========================================

today = date.today()

members = {}
entries = {}
ledger = []

processed_transactions = set()

transaction_owners = {}
transaction_baskets = {}
transaction_points_discounts = {}

coupon_store = CouponRedemptionStore()


# ==========================================
# CAMPAIGN INITIALIZATION
# ==========================================

campaigns = {

    "C001": Campaign.create(
        campaign_id="C001",
        budget_inr=100000,
        start_date=today,
        end_date=today + timedelta(days=30)
    )

}

campaigns["C001"].update_status(today)


# ==========================================
# COUPON INITIALIZATION
# ==========================================

coupons = {

    "SAVE20": PercentageCoupon(
        "SAVE20",
        20,
        today,
        today + timedelta(days=30),
        100,
        "C001"
    ),

    "FLAT100": FixedCoupon(
        "FLAT100",
        100,
        today,
        today + timedelta(days=30),
        100,
        "C001"
    ),

    "BUY2GET1": BuyXGetYCoupon(
        "BUY2GET1",
        2,
        1,
        today,
        today + timedelta(days=30),
        100,
        "C001",
        stackable=True
    )

}


# ==========================================
# INPUT VALIDATION
# ==========================================

def read_amount(prompt):

    amount = float(input(prompt))

    if not isfinite(amount) or amount < 0:
        raise ValueError("Invalid amount")

    return amount


def read_integer(prompt):

    value = int(input(prompt))

    if value < 0:
        raise ValueError("Value cannot be negative")

    return value


def get_member():

    member_id = input(
        "Enter Member ID: "
    ).strip()

    if member_id not in members:
        raise ValueError("Member not found")

    return member_id


def get_transaction_ref(member_id, entry_type):

    source_ref = input(
        "Enter Transaction Reference: "
    ).strip()

    if not source_ref:
        raise ValueError(
            "Transaction reference is required"
        )

    owner = transaction_owners.get(source_ref)

    if owner is not None and owner != member_id:
        raise ValueError(
            "Transaction belongs to another member"
        )

    key = (
        member_id,
        entry_type,
        source_ref
    )

    if key in processed_transactions:
        raise DuplicateTransactionError(
            "Transaction already processed"
        )

    return source_ref, key


def mark_transaction(member_id, source_ref, key):

    transaction_owners[source_ref] = member_id

    processed_transactions.add(key)


# ==========================================
# POINTS BALANCE
# ==========================================

def get_balance(member_id):

    return sum(
        entry["available_points"]
        for entry in entries[member_id]
        if entry["expires_at"] >= today
    )


def get_expiring_points(member_id):

    next_30_days = today + timedelta(days=30)

    return sum(
        entry["available_points"]
        for entry in entries[member_id]
        if today <= entry["expires_at"] <= next_30_days
    )


# ==========================================
# LEDGER RECORDING
# ==========================================

def record_ledger(entry):

    ledger.append({

        "entry_id": entry.entry_id,
        "member_id": entry.member_id,
        "entry_type": entry.entry_type,
        "points": entry.points,
        "source_ref": entry.source_ref,
        "campaign_id": entry.campaign_id,
        "created_at": entry.created_at,
        "expires_at": entry.expires_at

    })


# ==========================================
# MEMBERSHIP TIER
# ==========================================

def update_member_tier(member_id):

    try:

        cutoff = today.replace(
            year=today.year - 1
        )

    except ValueError:

        cutoff = today.replace(
            year=today.year - 1,
            day=28
        )

    earned = sum(
        entry["earned_points"]
        for entry in entries[member_id]
        if cutoff <= entry["created_at"] <= today
    )

    tier = calculate_tier(earned)

    members[member_id].tier = tier

    return earned, tier


# ==========================================
# TRANSACTION COUPON HELPERS
# ==========================================

def get_transaction_coupons(txn_id):

    return [
        record
        for record in coupon_store.get_all()
        if record.txn_id == txn_id
    ]


def get_coupon_discount(txn_id):

    return sum(
        record.value_applied
        for record in get_transaction_coupons(txn_id)
    )


# ==========================================
# CAMPAIGN HELPERS
# ==========================================

def get_campaign():

    print(
        "Available Campaigns:",
        ", ".join(campaigns)
    )

    campaign_id = input(
        "Enter Campaign ID: "
    ).strip().upper()

    if campaign_id not in campaigns:
        raise ValueError("Campaign not found")

    return campaigns[campaign_id]


def get_campaign_points(campaign_id):

    return sum(
        entry["available_points"]
        for member_entries in entries.values()
        for entry in member_entries
        if entry.get("campaign_id") == campaign_id
        and entry["expires_at"] >= today
    )


# ==========================================
# OPTION 1: REGISTER MEMBER
# ==========================================

def register_member():

    mobile = input(
        "Enter mobile number: "
    ).strip()

    email = input(
        "Enter email (optional): "
    ).strip()

    mobile_hash = Member.hash_mobile(mobile)

    if any(
        member.mobile_hash == mobile_hash
        for member in members.values()
    ):

        print("Member already registered")
        return

    member = Member.register(
        mobile,
        email or None
    )

    member_id = member.member_id

    members[member_id] = member
    entries[member_id] = []

    print("Member registered successfully")
    print("Member ID:", member_id)
    print("Default Tier:", member.tier)


# ==========================================
# OPTION 2: VIEW MEMBER DETAILS
# ==========================================

def view_member():

    member_id = get_member()

    member = members[member_id]

    earned, tier = update_member_tier(
        member_id
    )

    print("\n===== MEMBER DETAILS =====")

    print("Member ID:", member.member_id)
    print("Membership Tier:", tier)
    print("Created At:", member.created_at)
    print("Available Balance:", get_balance(member_id))
    print("Points Earned in Last 12 Months:", earned)

    print(
        "Points Expiring in Next 30 Days:",
        get_expiring_points(member_id)
    )


# ==========================================
# OPTION 3: EARN POINTS
# ==========================================

def earn_member_points():

    member_id = get_member()

    source_ref, key = get_transaction_ref(
        member_id,
        "earn"
    )

    campaign = get_campaign()

    if not (
        campaign.start_date <= today < campaign.end_date
    ) or campaign.status == "closed":

        raise ValueError("Campaign is not active")

    campaign.update_status(today)

    total = read_amount(
        "Enter grand total after discounts: "
    )

    tax = read_amount(
        "Enter tax amount: "
    )

    points = earn_points(total, tax)

    if points == 0:

        mark_transaction(
            member_id,
            source_ref,
            key
        )

        print("Points Earned: 0")

        print(
            "Available Balance:",
            get_balance(member_id)
        )

        return

    ledger_entry = PointsLedger.create(

        member_id=member_id,

        entry_type="earn",

        points=points,

        source_ref=source_ref,

        campaign_id=campaign.campaign_id,

        created_at=datetime.now(timezone.utc)

    )

    expiry_date = today + timedelta(
        days=EXPIRY_DAYS
    )

    ledger_entry.expires_at = expiry_date

    entry = {

        "entry_id": ledger_entry.entry_id,

        "available_points": points,

        "earned_points": points,

        "created_at": today,

        "expires_at": expiry_date,

        "campaign_id": campaign.campaign_id

    }

    entries[member_id].append(entry)

    record_ledger(ledger_entry)

    mark_transaction(
        member_id,
        source_ref,
        key
    )

    earned, tier = update_member_tier(
        member_id
    )

    print("Points Earned:", points)

    print(
        "Entry ID:",
        ledger_entry.entry_id
    )

    print("Campaign ID:", campaign.campaign_id)

    print("Expiry Date:", expiry_date)

    print(
        "Available Balance:",
        get_balance(member_id)
    )

    print("Membership Tier:", tier)


# ==========================================
# OPTION 4: CHECK POINTS BALANCE
# ==========================================

def check_balance():

    member_id = get_member()

    print(
        "Available Points:",
        get_balance(member_id)
    )

    print(
        "Points Expiring in Next 30 Days:",
        get_expiring_points(member_id)
    )


# ==========================================
# OPTION 5: REDEEM POINTS
# ==========================================

def redeem_member_points():

    member_id = get_member()

    source_ref, key = get_transaction_ref(
        member_id,
        "redeem"
    )

    previous_coupons = get_transaction_coupons(
        source_ref
    )

    selected = [
        coupons[record.code]
        for record in previous_coupons
    ]

    if not check_stacking(selected, 1):

        raise ValueError(
            "Stacking not allowed"
        )

    points = read_integer(
        "Enter points to redeem: "
    )

    result = redeem_fifo(
        entries[member_id],
        points,
        today
    )

    # Prevent excessive combined discounts
    # when the transaction basket is known.

    basket = transaction_baskets.get(source_ref)

    if basket is not None:

        total_discount = (
            result["discount"]
            + get_coupon_discount(source_ref)
        )

        if total_discount > basket:

            raise ValueError(
                "Combined discounts exceed basket amount"
            )

    # Create the ledger record before updating
    # the available balance.

    ledger_entry = PointsLedger.create(

        member_id=member_id,

        entry_type="redeem",

        points=-points,

        source_ref=source_ref

    )

    # Apply FIFO consumption.

    for item in result["consumed"]:

        for entry in entries[member_id]:

            if entry["entry_id"] == item["entry_id"]:

                entry["available_points"] -= (
                    item["points"]
                )

    record_ledger(ledger_entry)

    mark_transaction(
        member_id,
        source_ref,
        key
    )

    transaction_points_discounts[source_ref] = (
        result["discount"]
    )

    print("Redemption successful")

    print(
        "Entry ID:",
        ledger_entry.entry_id
    )

    print(
        "Discount: Rs.",
        result["discount"]
    )

    print(
        "Remaining Balance:",
        result["balance"]
    )

    print("\nFIFO Consumption:")

    for item in result["consumed"]:

        print(
            "Earn Entry:",
            item["entry_id"],
            "| Points Used:",
            item["points"]
        )


# ==========================================
# OPTION 6: MEMBERSHIP TIER
# ==========================================

def view_membership_tier():

    member_id = get_member()

    earned, tier = update_member_tier(
        member_id
    )

    print(
        "Points Earned in Last 12 Months:",
        earned
    )

    print("Membership Tier:", tier)


# ==========================================
# OPTION 7: VALIDATE AND REDEEM COUPON
# ==========================================

def validate_and_redeem_coupon():

    member_id = get_member()

    print(
        "Available Coupons:",
        ", ".join(coupons)
    )

    code = input(
        "Enter coupon code: "
    ).strip().upper()

    if code not in coupons:

        print("Invalid coupon code")
        return

    coupon = coupons[code]

    campaign = campaigns[coupon.campaign_id]

    if not (
        campaign.start_date <= today < campaign.end_date
    ) or campaign.status == "closed":

        print("Invalid coupon: campaign is not active")
        return

    txn_id = input(
        "Enter Transaction Reference: "
    ).strip()

    if not txn_id:

        raise ValueError(
            "Transaction reference is required"
        )

    owner = transaction_owners.get(txn_id)

    if owner is not None and owner != member_id:

        raise ValueError(
            "Transaction belongs to another member"
        )

    basket = read_amount(
        "Enter basket amount: "
    )

    if basket < 500:

        print(
            "Invalid coupon: minimum basket amount not met"
        )

        return

    previous_basket = transaction_baskets.get(txn_id)

    if previous_basket is not None:

        if previous_basket != basket:

            raise ValueError(
                "Basket amount does not match "
                "the existing transaction"
            )

    previous_records = get_transaction_coupons(
        txn_id
    )

    # Prevent the same coupon being used
    # twice on the same transaction.

    if any(
        record.code == code
        for record in previous_records
    ):

        print(
            "Invalid coupon: already used "
            "on this transaction"
        )

        return

    # Check stacking using actual transaction records.

    selected_coupons = [
        coupons[record.code]
        for record in previous_records
    ]

    selected_coupons.append(coupon)

    points_count = int(
        (member_id, "redeem", txn_id)
        in processed_transactions
    )

    if not check_stacking(
        selected_coupons,
        points_count
    ):

        print(
            "Invalid coupon: stacking not allowed"
        )

        return

    cheapest_price = 0
    free_units = 0

    # Buy X Get Y coupon calculation.

    if isinstance(coupon, BuyXGetYCoupon):

        quantity = read_integer(
            "Enter total item quantity: "
        )

        cheapest_price = read_amount(
            "Enter cheapest item price: "
        )

        free_units = (

            quantity //
            (coupon.buy_x + coupon.get_y)

        ) * coupon.get_y

        if free_units == 0:

            print("Insufficient item quantity")
            return

        if cheapest_price * quantity > basket:

            raise ValueError(
                "Invalid basket values"
            )

    # Automatically validate usage limits.

    result = coupon_store.validate(

        coupon,

        member_id,

        basket,

        today,

        stacking_allowed=True,

        cheapest_unit_price=cheapest_price,

        free_units=free_units

    )

    if not result["valid"]:

        print(
            "Invalid coupon:",
            result["reason"]
        )

        return

    discount = result["discount_inr"]

    previous_discount = get_coupon_discount(
        txn_id
    )

    points_discount = transaction_points_discounts.get(
        txn_id,
        0
    )

    combined_discount = (

        previous_discount
        + points_discount
        + discount

    )

    if combined_discount > basket:

        print(
            "Invalid coupon: combined discounts "
            "exceed basket amount"
        )

        return

    print("Coupon is valid")

    print(
        "Coupon Discount: Rs.",
        discount
    )

    print(
        "Total Transaction Discount: Rs.",
        combined_discount
    )

    print(
        "Final Amount: Rs.",
        round(basket - combined_discount, 2)
    )

    confirm = input(
        "Redeem coupon? (y/n): "
    ).strip().lower()

    if confirm != "y":

        print("Coupon redemption cancelled")
        return

    # Record the successful coupon redemption.

    result = coupon_store.redeem(

        coupon,

        member_id,

        txn_id,

        basket,

        today,

        stacking_allowed=True,

        cheapest_unit_price=cheapest_price,

        free_units=free_units

    )

    if not result["valid"]:

        print(
            "Invalid coupon:",
            result["reason"]
        )

        return

    transaction_owners[txn_id] = member_id

    transaction_baskets[txn_id] = basket

    print("Coupon redeemed successfully")

    print(
        "Redemption ID:",
        result["redemption_id"]
    )

    print(
        "Total Coupon Uses:",
        coupon_store.total_uses(code)
    )

    print(
        "Member Usage:",
        coupon_store.member_uses(
            code,
            member_id
        )
    )


# ==========================================
# OPTION 8: CHECK COUPON STACKING
# ==========================================

def check_coupon_stacking():

    codes = input(
        "Enter coupon codes separated by comma: "
    ).strip()

    selected = []
    selected_codes = set()

    if codes:

        for code in codes.upper().split(","):

            code = code.strip()

            if code not in coupons:

                raise ValueError(
                    "Invalid coupon code"
                )

            if code in selected_codes:

                print("Stacking not allowed")
                return

            selected_codes.add(code)

            selected.append(coupons[code])

    count = read_integer(
        "Number of points redemptions: "
    )

    if check_stacking(selected, count):

        print("Stacking allowed")

    else:

        print("Stacking not allowed")


# ==========================================
# OPTION 9: RUN EXPIRY JOB
# ==========================================

def run_points_expiry():

    total_expired = 0

    for member_id in members:

        result = run_expiry_job(
            entries[member_id],
            today
        )

        total_expired += (
            result["expired_points"]
        )

        for record in result["expiry_entries"]:

            original_entry = next(

                (
                    entry
                    for entry in entries[member_id]
                    if entry["entry_id"]
                    == record["source_ref"]
                ),

                {}

            )

            expiry_entry = PointsLedger.create(

                member_id=member_id,

                entry_type="expire",

                points=record["points"],

                source_ref=record["source_ref"],

                campaign_id=original_entry.get(
                    "campaign_id"
                )

            )

            record_ledger(expiry_entry)

    print("Expiry job completed")

    print("Processing Date:", today)

    print(
        "Expired Points:",
        total_expired
    )


# ==========================================
# OPTION 10: CAMPAIGN LIABILITY
# ==========================================

def view_campaign_liability():

    campaign = get_campaign()

    campaign_id = campaign.campaign_id

    if campaign.status == "closed":

        result = campaign.liability_report()

    else:

        # Automatically calculate outstanding
        # points belonging to this campaign.

        unredeemed_points = get_campaign_points(
            campaign_id
        )

        # Coupon issuance values are not yet stored.
        # Obtain the outstanding value from the user.

        unredeemed_coupon_value = read_amount(
            "Enter total issued but unredeemed "
            "coupon value: "
        )

        campaign.update_status(

            today,

            unredeemed_points,

            unredeemed_coupon_value

        )

        result = campaign.liability_report(

            unredeemed_points,

            unredeemed_coupon_value

        )

    print("\n===== CAMPAIGN LIABILITY REPORT =====")

    print("Campaign ID:", campaign_id)

    print("Campaign Status:", campaign.status)

    print("Start Date:", campaign.start_date)

    print("End Date:", campaign.end_date)

    print(
        "Campaign Budget: Rs.",
        result["budget_inr"]
    )

    print(
        "Outstanding Points Value: Rs.",
        result["points_value"]
    )

    print(
        "Outstanding Coupon Value: Rs.",
        result["coupon_value"]
    )

    print(
        "Total Liability: Rs.",
        result["liability_inr"]
    )

    print(
        "Budget Used:",
        result["percent_used"],
        "%"
    )

    print(
        "Remaining Budget: Rs.",
        result["remaining_budget"]
    )

    if result["alert"]:

        print(
            "ALERT: Budget threshold reached"
        )

    else:

        print(
            "Budget is within threshold"
        )


# ==========================================
# OPTION 11: VIEW LEDGER
# ==========================================

def view_ledger():

    redemption_records = coupon_store.get_all()

    if not ledger and not redemption_records:

        print("No transactions available")
        return

    print("\n===== POINTS TRANSACTION LEDGER =====")

    if not ledger:

        print("No points transactions available")

    for number, record in enumerate(
        ledger,
        start=1
    ):

        print("\nRecord:", number)

        print(
            "Entry ID:",
            record["entry_id"]
        )

        print(
            "Member ID:",
            record["member_id"]
        )

        print(
            "Entry Type:",
            record["entry_type"]
        )

        print(
            "Points:",
            record["points"]
        )

        print(
            "Source Reference:",
            record["source_ref"]
        )

        print(
            "Campaign ID:",
            record["campaign_id"]
        )

        print(
            "Created At:",
            record["created_at"]
        )

        print(
            "Expires At:",
            record["expires_at"]
        )

        print("-" * 50)

    print("\n===== COUPON REDEMPTION HISTORY =====")

    if not redemption_records:

        print("No coupon redemptions available")

    for number, record in enumerate(
        redemption_records,
        start=1
    ):

        print("\nRedemption:", number)

        print("Redemption ID:", record.id)

        print("Coupon Code:", record.code)

        print("Member ID:", record.member_id)

        print("Transaction ID:", record.txn_id)

        print(
            "Discount: Rs.",
            record.value_applied
        )

        print(
            "Redeemed At:",
            record.redeemed_at
        )

        print("-" * 50)


# ==========================================
# DISPLAY MENU
# ==========================================

def display_menu():

    print("\n===== LOYALTY PROGRAMME =====")

    print("1. Register Member")
    print("2. View Member Details")
    print("3. Earn Points")
    print("4. Check Points Balance")
    print("5. Redeem Points")
    print("6. View Membership Tier")
    print("7. Validate and Redeem Coupon")
    print("8. Check Coupon Stacking")
    print("9. Run Expiry Job")
    print("10. Calculate Campaign Liability")
    print("11. View Ledger")
    print("12. Exit")


# ==========================================
# MAIN APPLICATION
# ==========================================

def main():

    global today

    operations = {

        "1": register_member,

        "2": view_member,

        "3": earn_member_points,

        "4": check_balance,

        "5": redeem_member_points,

        "6": view_membership_tier,

        "7": validate_and_redeem_coupon,

        "8": check_coupon_stacking,

        "9": run_points_expiry,

        "10": view_campaign_liability,

        "11": view_ledger

    }

    while True:

        today = date.today()

        display_menu()

        try:

            choice = input(
                "Enter choice: "
            ).strip()

            if choice == "12":

                print("Thank you!")
                break

            operation = operations.get(choice)

            if operation is None:

                print("Invalid choice")
                continue

            operation()

        except ValueError as error:

            print("Error:", error)

        except (KeyboardInterrupt, EOFError):

            print("\nApplication closed safely")
            break


# ==========================================
# ENTRY POINT
# ==========================================

if __name__ == "__main__":
    main()