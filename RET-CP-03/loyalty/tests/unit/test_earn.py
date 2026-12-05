from loyalty.domain.earn import earn_points
def test_earned_points():
    result = earn_points(1250)
    assert result == 12