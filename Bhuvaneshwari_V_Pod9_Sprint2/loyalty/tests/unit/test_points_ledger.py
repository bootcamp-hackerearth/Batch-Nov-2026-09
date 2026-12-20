import uuid

from datetime import date, timedelta

import pytest

from sqlalchemy.exc import IntegrityError, OperationalError

from loyalty.models.points_ledger import PointsLedger


# Helper function for creating earn entries
def create_earn(member_id, source_ref=None):

    return PointsLedger(
        member_id=member_id,
        entry_type="earn",
        points=500,
        source_ref=source_ref or str(uuid.uuid4()),
        expires_at=date.today() + timedelta(days=365)
    )


# L-01: Successful earn entry
def test_earn_entry(session, sample_member):

    entry = create_earn(sample_member.member_id)

    session.add(entry)
    session.flush()

    assert entry.entry_id is not None
    assert entry.points == 500
    assert entry.entry_type == "earn"


# L-02: Successful redeem entry
def test_redeem_entry(session, sample_member):

    entry = PointsLedger(
        member_id=sample_member.member_id,
        entry_type="redeem",
        points=-200,
        source_ref=str(uuid.uuid4())
    )

    session.add(entry)
    session.flush()

    assert entry.points == -200
    assert entry.expires_at is None


# L-03: Invalid transaction type
def test_invalid_entry_type(session, sample_member):

    entry = create_earn(sample_member.member_id)

    entry.entry_type = "invalid"

    session.add(entry)

    with pytest.raises(
        (IntegrityError, OperationalError)
    ) as exc_info:

        session.flush()

    assert exc_info.value.orig.args[0] == 3819

    session.rollback()


# L-04: Duplicate earn transaction
def test_duplicate_transaction(session, sample_member):

    reference = str(uuid.uuid4())

    entry1 = create_earn(
        sample_member.member_id,
        reference
    )

    session.add(entry1)
    session.flush()

    entry2 = create_earn(
        sample_member.member_id,
        reference
    )

    session.add(entry2)

    with pytest.raises(IntegrityError) as exc_info:

        session.flush()

    assert exc_info.value.orig.args[0] == 1062

    session.rollback()


# L-05: Unknown member foreign key
def test_invalid_member(session):

    entry = create_earn(str(uuid.uuid4()))

    session.add(entry)

    with pytest.raises(IntegrityError) as exc_info:

        session.flush()

    assert exc_info.value.orig.args[0] == 1452

    session.rollback()


# L-06: Missing expiry date
def test_missing_expiry(session, sample_member):

    entry = create_earn(sample_member.member_id)

    entry.expires_at = None

    session.add(entry)

    with pytest.raises(
        (IntegrityError, OperationalError)
    ) as exc_info:

        session.flush()

    assert exc_info.value.orig.args[0] == 3819

    session.rollback()


# L-07: Member relationship
def test_member_relationship(session, sample_member):

    entry = create_earn(sample_member.member_id)

    session.add(entry)
    session.flush()

    assert entry.member.member_id == sample_member.member_id

    assert entry.member.tier == "Silver"