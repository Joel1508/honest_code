import pytest

from code.percentage import percentage


def test_quarter():
    assert percentage(1, 4) == 25.0


def test_three_eighths():
    assert percentage(3, 8) == 37.5


def test_one_third_repeating():
    assert percentage(1, 3) == pytest.approx(33.333, abs=0.01)


def test_seven_eighths():
    assert percentage(7, 8) == 87.5
