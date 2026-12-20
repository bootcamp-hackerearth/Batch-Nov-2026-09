import uuid

from decimal import Decimal

import pytest

from sqlalchemy.exc import IntegrityError, OperationalError

from loyalty.models.coupon_redemption import CouponRedemption


# Helper function to create redemption records
def create_redemption(
    sample_member,
    sample_coupon,
    **changes
):

    data = {
        "code": sample_coupon.code,
        "member_id": sample_member.member_id,
        "txn_id": str(uuid.uuid4()),
        "value_applied": Decimal("100.00")
    }

    data.update(changes)

    return CouponRedemption(**data)


# CR-01: Successful redemption record
def test_create_redemption(
    session,
    sample_member,
    sample_coupon
):

    redemption = create_redemption(
        sample_member,
        sample_coupon
    )

    session.add(redemption)
    session.flush()

    assert redemption.id is not None

    assert redemption.value_applied == Decimal("100.00")


# CR-02: Duplicate coupon transaction
def test_duplicate_redemption(
    session,
    sample_member,
    sample_coupon
):

    txn_id = str(uuid.uuid4())

    redemption1 = create_redemption(
        sample_member,
        sample_coupon,
        txn_id=txn_id
    )

    session.add(redemption1)
    session.flush()

    redemption2 = create_redemption(
        sample_member,
        sample_coupon,
        txn_id=txn_id
    )

    session.add(redemption2)

    with pytest.raises(IntegrityError) as exc_info:

        session.flush()

    assert exc_info.value.orig.args[0] == 1062

    session.rollback()


# CR-03: Invalid coupon foreign key
def test_invalid_coupon(
    session,
    sample_member,
    sample_coupon
):

    redemption = create_redemption(
        sample_member,
        sample_coupon,
        code="UNKNOWN-" + uuid.uuid4().hex[:10]
    )

    session.add(redemption)

    with pytest.raises(IntegrityError) as exc_info:

        session.flush()

    assert exc_info.value.orig.args[0] == 1452

    session.rollback()


# CR-04: Invalid member foreign key
def test_invalid_member(
    session,
    sample_member,
    sample_coupon
):

    redemption = create_redemption(
        sample_member,
        sample_coupon,
        member_id=str(uuid.uuid4())
    )

    session.add(redemption)

    with pytest.raises(IntegrityError) as exc_info:

        session.flush()

    assert exc_info.value.orig.args[0] == 1452

    session.rollback()


# CR-05: Negative discount
def test_negative_discount(
    session,
    sample_member,
    sample_coupon
):

    redemption = create_redemption(
        sample_member,
        sample_coupon,
        value_applied=Decimal("-100.00")
    )

    session.add(redemption)

    with pytest.raises(
        (IntegrityError, OperationalError)
    ) as exc_info:

        session.flush()

    assert exc_info.value.orig.args[0] == 3819

    session.rollback()


# CR-06: ORM relationships
def test_redemption_relationships(
    session,
    sample_member,
    sample_coupon
):

    redemption = create_redemption(
        sample_member,
        sample_coupon
    )

    session.add(redemption)
    session.flush()

    assert redemption.member.member_id == sample_member.member_id

    assert redemption.coupon.code == sample_coupon.code