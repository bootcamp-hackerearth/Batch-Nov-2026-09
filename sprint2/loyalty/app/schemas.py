from dataclasses import dataclass

from datetime import date
from typing import Optional

from typing import Optional
from app.domain.contact import ContactHasher
from flask import request
from typing import Optional

from app.errors import ValidationError
import uuid
from decimal import Decimal, InvalidOperation, ROUND_HALF_UP
from typing import Tuple

from app.errors import UnprocessableError
from app.domain.basket import Basket, BasketItem

def get_json_body(error_cls=ValidationError) -> dict:
    data = request.get_json(silent=True)
    if not isinstance(data, dict):
        raise error_cls("request body must be a JSON object")
    return data


@dataclass(frozen=True)
class RedeemRequest:
    member_id: str
    points: int
    source_ref: str

    @classmethod
    def from_json(cls, data: dict) -> "RedeemRequest":
        errors = {}

        member_id = data.get("member_id")
        if not isinstance(member_id, str) or not member_id.strip():
            errors["member_id"] = "required, non-empty string"

        points = data.get("points")
        if isinstance(points, bool) or not isinstance(points, int):
            errors["points"] = "required, must be an integer"

        source_ref = data.get("source_ref")
        if not isinstance(source_ref, str) or not source_ref.strip():
            errors["source_ref"] = "required, non-empty string"
        elif len(source_ref.strip()) > 100:
            errors["source_ref"] = "must be at most 100 characters"

        if errors:
            raise ValidationError("invalid request body", errors)
        return cls(member_id.strip(), points, source_ref.strip())




MAX_MONEY = Decimal("100000000")        # NUMERIC(10,2) limit for value_applied


def parse_money(value, field, errors):
    if isinstance(value, bool) or not isinstance(value, (int, float, str)):
        errors[field] = "required, must be a number"
        return None
    try:
        amount = Decimal(str(value).strip())
    except InvalidOperation:
        errors[field] = "must be a number"
        return None
    if not amount.is_finite() or amount < 0:
        errors[field] = "must be zero or more"
        return None
    if amount >= MAX_MONEY:
        errors[field] = "too large"
        return None
    return amount


def required_str(data, field, errors, max_len):
    value = data.get(field)
    if not isinstance(value, str) or not value.strip():
        errors[field] = "required, non-empty string"
        return None
    if len(value.strip()) > max_len:
        errors[field] = f"must be at most {max_len} characters"
        return None
    return value.strip()


@dataclass(frozen=True)
class ValidateCouponRequest:
    code: str
    member_id: str
    basket: Basket
    other_coupons: Tuple[str, ...]

    @classmethod
    def from_json(cls, data: dict) -> "ValidateCouponRequest":
        errors = {}
        code = required_str(data, "code", errors, 50)
        member_id = required_str(data, "member_id", errors, 36)
        total = parse_money(data.get("basket_total_inr"), "basket_total_inr", errors)
        items = cls._parse_items(data.get("items", []), errors)
        others = cls._parse_codes(data.get("other_coupons", []), errors)
        if errors:
            raise UnprocessableError("invalid request body", errors)      # 422 per TDD section 14
        return cls(code, member_id, Basket(total, tuple(items)), tuple(others))

    @staticmethod
    def _parse_items(raw, errors):
        if not isinstance(raw, list):
            errors["items"] = "must be a list"
            return []
        items = []
        for i, row in enumerate(raw):
            key, before = f"items[{i}]", len(errors)
            if not isinstance(row, dict):
                errors[key] = "must be an object"
                continue
            sku, qty = row.get("sku_id"), row.get("qty")
            if not isinstance(sku, str) or not sku.strip():
                errors[f"{key}.sku_id"] = "required, non-empty string"
            if isinstance(qty, bool) or not isinstance(qty, int) or qty <= 0:
                errors[f"{key}.qty"] = "required, must be a positive integer"
            price = parse_money(row.get("unit_price"), f"{key}.unit_price", errors)
            if len(errors) == before:
                items.append(BasketItem(sku.strip(), qty, price))
        return items

    @staticmethod
    def _parse_codes(raw, errors):
        if not isinstance(raw, list) or not all(isinstance(c, str) and c.strip() for c in raw):
            errors["other_coupons"] = "must be a list of coupon codes"
            return []
        return [c.strip() for c in raw]


@dataclass(frozen=True)
class RedeemCouponRequest:
    code: str
    member_id: str
    txn_id: str
    discount_inr: Decimal
    other_coupons: Tuple[str, ...]

    @classmethod
    def from_json(cls, data: dict) -> "RedeemCouponRequest":
        errors = {}

        code = required_str(data, "code", errors, 50)
        member_id = required_str(data, "member_id", errors, 36)

        txn_id = None
        try:
            txn_id = str(uuid.UUID(str(data.get("txn_id"))))
        except (ValueError, TypeError, AttributeError):
            errors["txn_id"] = "required, must be a UUID"

        discount = parse_money(
            data.get("discount_inr"),
            "discount_inr",
            errors
        )

        # NEW: Parse other coupon codes
        others = ValidateCouponRequest._parse_codes(
            data.get("other_coupons", []),
            errors
        )

        if errors:
            raise UnprocessableError("invalid request body", errors)

        return cls(
            code,
            member_id,
            txn_id,
            discount.quantize(
                Decimal("0.01"),
                rounding=ROUND_HALF_UP
            ),
            tuple(others)
        )


MAX_NET = Decimal("1000000000")


def parse_number(value, field, errors):
    """A number that may be negative. The sign is a business rule (422), not a format error."""
    if isinstance(value, bool) or not isinstance(value, (int, float, str)):
        errors[field] = "required, must be a number"
        return None
    try:
        amount = Decimal(str(value).strip())
    except InvalidOperation:
        errors[field] = "must be a number"
        return None
    if not amount.is_finite() or abs(amount) >= MAX_NET:
        errors[field] = "out of range"
        return None
    return amount


@dataclass(frozen=True)
class EarnRequest:
    member_id: str
    source_ref: str
    net_amount_inr: Decimal
    campaign_id: Optional[str] = None

    @classmethod
    def from_json(cls, data: dict) -> "EarnRequest":
        errors = {}
        member_id = required_str(data, "member_id", errors, 36)
        source_ref = required_str(data, "source_ref", errors, 100)
        net = parse_number(data.get("net_amount_inr"), "net_amount_inr", errors)

        campaign_id = None
        if data.get("campaign_id") is not None:          # optional
            campaign_id = required_str(data, "campaign_id", errors, 50)

        if errors:
            raise ValidationError("invalid request body", errors)
        return cls(member_id, source_ref, net, campaign_id)

@dataclass(frozen=True)
class RegisterMemberRequest:
    """Holds only hashes. The raw mobile and email are gone once this object exists."""
    mobile_hash: str
    email_hash: Optional[str]

    @classmethod
    def from_json(cls, data: dict) -> "RegisterMemberRequest":
        errors, mobile_hash, email_hash = {}, None, None

        mobile = data.get("mobile")
        if not isinstance(mobile, str) or not mobile.strip():
            errors["mobile"] = "required, non-empty string"
        else:
            normalised = ContactHasher.normalise_mobile(mobile)
            if normalised is None:
                errors["mobile"] = "must be a valid 10-digit Indian mobile number"
            else:
                mobile_hash = ContactHasher.sha256(normalised)

        email = data.get("email")                              # optional
        if email is not None:
            normalised = ContactHasher.normalise_email(email) if isinstance(email, str) else None
            if normalised is None:
                errors["email"] = "must be a valid email address"
            else:
                email_hash = ContactHasher.sha256(normalised)

        if errors:
            raise ValidationError("invalid request body", errors)
        return cls(mobile_hash, email_hash)


@dataclass(frozen=True)
class LedgerQuery:
    """Optional paging. With no parameters the whole ledger is returned."""
    limit: Optional[int]
    offset: int

    @classmethod
    def from_args(cls, args) -> "LedgerQuery":
        errors = {}
        limit = cls._int(args, "limit", None, 1, 1000, errors)
        offset = cls._int(args, "offset", 0, 0, 10 ** 9, errors)
        if errors:
            raise ValidationError("invalid query parameters", errors)
        return cls(limit, offset)

    @staticmethod
    def _int(args, name, default, low, high, errors):
        raw = args.get(name)
        if raw is None:
            return default
        try:
            value = int(raw)
        except ValueError:
            errors[name] = "must be an integer"
            return default
        if not low <= value <= high:
            errors[name] = f"must be between {low} and {high}"
            return default
        return value

def get_optional_json_body() -> dict:
    """The body is optional for the maintenance endpoints. An empty body means '{}'."""
    data = request.get_json(silent=True)
    if data is None:
        return {}
    if not isinstance(data, dict):
        raise ValidationError("request body must be a JSON object")
    return data


@dataclass(frozen=True)
class MaintenanceRequest:
    as_of: Optional[date]
    member_id: Optional[str]

    @classmethod
    def from_json(cls, data: dict) -> "MaintenanceRequest":
        errors, as_of, member_id = {}, None, None

        if data.get("as_of") is not None:
            raw = data["as_of"]
            try:
                as_of = date.fromisoformat(raw) if isinstance(raw, str) else None
            except ValueError:
                as_of = None
            if as_of is None:
                errors["as_of"] = "must be a date like 2027-12-31"

        if data.get("member_id") is not None:
            member_id = required_str(data, "member_id", errors, 36)

        if errors:
            raise ValidationError("invalid request body", errors)
        return cls(as_of, member_id)