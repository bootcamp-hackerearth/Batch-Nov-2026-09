import pytest

from loyalty.domain.earn import create_points_calculator


@pytest.mark.parametrize("amount, expected", [
    (0, 0),
    (99, 0),
    (100, 1),
    (500, 5),
    (1250, 12),
    (2500, 25)
])
def test_standard_calculator(amount, expected):

    calculator = create_points_calculator()

    assert calculator(amount) == expected


def test_closure_independence():

    calculator1 = create_points_calculator(1)
    calculator2 = create_points_calculator(2)

    assert calculator1(1250) == 12
    assert calculator2(1250) == 24
    assert calculator1(1250) == 12


@pytest.mark.parametrize("rate", [
    0,
    -1,
    1.5,
    True
])
def test_invalid_rate(rate):

    with pytest.raises(ValueError):
        create_points_calculator(rate)


def test_negative_amount():

    calculator = create_points_calculator()

    with pytest.raises(ValueError):
        calculator(-100)


def test_callable_return():

    calculator = create_points_calculator()

    assert callable(calculator)