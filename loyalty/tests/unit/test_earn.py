
from loyalty.domain.earn import calculate_earn_points


def test_earn_points_t01():
    points = calculate_earn_points(
        grand_total=1350,
        tax=100
    )

    assert points == 12


def test_earn_points_with_exact_hundred():
    points = calculate_earn_points(
        grand_total=1200,
        tax=100
    )

    assert points == 11


def test_earn_points_round_down():
    points = calculate_earn_points(
        grand_total=1399,
        tax=100
    )

    assert points == 12


def test_earn_points_below_hundred():
    points = calculate_earn_points(
        grand_total=150,
        tax=100
    )

    assert points == 0


def test_earn_points_zero_net_amount():
    points = calculate_earn_points(
        grand_total=100,
        tax=100
    )

    assert points == 0
