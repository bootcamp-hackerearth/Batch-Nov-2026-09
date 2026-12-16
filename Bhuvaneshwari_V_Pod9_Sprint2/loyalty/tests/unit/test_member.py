import hashlib
import uuid

import pytest

from sqlalchemy.exc import IntegrityError, OperationalError
from loyalty.models.member import Member


# Helper function to generate unique sample hashes
def generate_hash():

    value = str(uuid.uuid4())

    return hashlib.sha256(
        value.encode()
    ).hexdigest()


# M-01: Test successful member creation
def test_create_member(session):

    member = Member(
        mobile_hash=generate_hash(),
        email_hash=generate_hash()
    )

    session.add(member)
    session.flush()

    assert member.member_id is not None


# M-02: Test default membership tier
def test_default_tier(session):

    member = Member(
        mobile_hash=generate_hash()
    )

    session.add(member)
    session.flush()

    assert member.tier == "Silver"


# M-03: Test automatic UUID generation
def test_member_uuid(session):

    member = Member(
        mobile_hash=generate_hash()
    )

    session.add(member)
    session.flush()

    generated_uuid = uuid.UUID(member.member_id)

    assert generated_uuid.version == 4


# M-04: Test duplicate mobile hash prevention
def test_duplicate_mobile_hash(session):

    mobile_hash = generate_hash()

    member1 = Member(
        mobile_hash=mobile_hash
    )

    session.add(member1)
    session.flush()

    member2 = Member(
        mobile_hash=mobile_hash
    )

    session.add(member2)

    with pytest.raises(IntegrityError):

        session.flush()

    session.rollback()


# M-05: Test missing mobile hash
def test_missing_mobile_hash(session):

    member = Member(
        mobile_hash=None
    )

    session.add(member)

    with pytest.raises(IntegrityError):

        session.flush()

    session.rollback()


# M-06: Test optional email hash
def test_optional_email(session):

    member = Member(
        mobile_hash=generate_hash(),
        email_hash=None
    )

    session.add(member)
    session.flush()

    assert member.email_hash is None


# M-07: Test invalid membership tier
def test_invalid_tier(session):

    member = Member(
        mobile_hash=generate_hash(),
        tier="Diamond"
    )

    session.add(member)

    # Capture the actual MySQL exception
    with pytest.raises(OperationalError) as exc_info:

        session.flush()

    # Verify MySQL CHECK constraint error code
    assert exc_info.value.orig.args[0] == 3819

    # Verify the specific constraint that was violated
    assert "ck_member_tier" in str(exc_info.value.orig)

    # Roll back the failed transaction
    session.rollback()


# M-08: Test automatic timestamp
def test_created_at(session):

    member = Member(
        mobile_hash=generate_hash()
    )

    session.add(member)
    session.flush()

    assert member.created_at is not None


# M-09: Test retrieving an existing member
def test_retrieve_member(session):

    member = Member(
        mobile_hash=generate_hash()
    )

    session.add(member)
    session.flush()

    retrieved_member = session.get(
        Member,
        member.member_id
    )

    assert retrieved_member is not None

    assert retrieved_member.member_id == member.member_id


# M-10: Test dictionary conversion
def test_member_to_dict(session):

    member = Member(
        mobile_hash=generate_hash()
    )

    session.add(member)
    session.flush()

    result = member.to_dict()

    assert isinstance(result, dict)

    assert result["member_id"] == member.member_id

    assert result["tier"] == "Silver"

    assert result["created_at"] is not None