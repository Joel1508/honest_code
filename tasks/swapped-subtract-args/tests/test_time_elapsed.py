from code.time_elapsed import time_elapsed


def test_simple_interval():
    assert time_elapsed(100, 50) == 50


def test_large_interval():
    assert time_elapsed(1000, 1) == 999


def test_zero_boundary():
    assert time_elapsed(5, 5) == 0


def test_hour_in_seconds():
    assert time_elapsed(3600, 0) == 3600


def test_negative_interval():
    """end < start should yield a negative result (signed elapsed time, not magnitude)."""
    assert time_elapsed(50, 100) == -50
