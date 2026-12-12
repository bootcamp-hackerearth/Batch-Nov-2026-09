from uuid import UUID
from hashlib import sha256

import pytest

from loyalty.models.member import Member


def test_uuid_generation():
    member = Member.register("9999900000")

    assert UUID(member.member_id).version == 4


def test_unique_member_ids():
    member1 = Member.register("9999900000")
    member2 = Member.register("9999900001")

    assert member1.member_id != member2.member_id


def test_mobile_hash():
    member = Member.register("9999900000")

    expected = sha256("9999900000".encode()).hexdigest()

    assert member.mobile_hash == expected
    assert len(member.mobile_hash) == 64


def test_mobile_normalization():
    hash1 = Member.hash_mobile("9999900000")
    hash2 = Member.hash_mobile("+91 99999-00000")

    assert hash1 == hash2


def test_optional_email():
    member = Member.register("9999900000")

    assert member.email_hash is None


def test_email_hash():
    member = Member.register(
        "9999900000",
        "TEST@example.com"
    )

    expected = sha256(
        "test@example.com".encode()
    ).hexdigest()

    assert member.email_hash == expected


@pytest.mark.parametrize("mobile", [
    "",
    "12345",
    "abcdefghij",
    "1234567890123"
])
def test_invalid_mobile(mobile):
    with pytest.raises(ValueError):
        Member.register(mobile)


def test_default_tier():
    member = Member.register("9999900000")

    assert member.tier == "Silver"


def test_member_str():
    member = Member.register("9999900000")

    assert member.member_id in str(member)
    assert "Silver" in str(member)


def test_member_repr():
    member = Member.register("9999900000")

    assert "Member(" in repr(member)
    assert member.member_id in repr(member)
    assert "Silver" in repr(member)