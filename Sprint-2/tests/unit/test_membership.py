from loyalty.domain.membership import calculate_membership_tier


# Tests the Silver tier below 5,000 points.
def test_silver_tier():
    assert calculate_membership_tier(4999) == "Silver"


# Tests the Gold tier from 5,000 points.
def test_gold_tier():
    assert calculate_membership_tier(5000) == "Gold"


# Tests the Platinum tier from 20,000 points.
def test_platinum_tier():
    assert calculate_membership_tier(20000) == "Platinum"