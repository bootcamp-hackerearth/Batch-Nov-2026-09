import logging

import pytest

from loyalty.utils.decorators import log_execution
from loyalty.domain.earn import earn_points


def test_decorator_return_value():

    @log_execution
    def add(a, b):
        return a + b

    assert add(10, 20) == 30


def test_function_name_preserved():

    @log_execution
    def sample_function():
        return "Success"

    assert sample_function.__name__ == "sample_function"


def test_keyword_arguments():

    @log_execution
    def multiply(a, b):
        return a * b

    assert multiply(a=5, b=4) == 20


def test_exception_propagation():

    @log_execution
    def invalid_function():
        raise ValueError("Invalid input")

    with pytest.raises(ValueError, match="Invalid input"):
        invalid_function()


def test_execution_logging(caplog):

    with caplog.at_level(logging.INFO):
        earn_points(1350, 100)

    assert "Executing function: earn_points" in caplog.text
    assert "Completed: earn_points" in caplog.text


def test_execution_time_logging(caplog):

    with caplog.at_level(logging.INFO):
        earn_points(1350, 100)

    assert "execution time:" in caplog.text


def test_exception_logging(caplog):

    with caplog.at_level(logging.INFO):

        with pytest.raises(ValueError):
            earn_points(100, 200)

    assert "Failed: earn_points" in caplog.text
    assert "execution time:" in caplog.text


def test_existing_earn_function():
    assert earn_points(1350, 100) == 12