from datetime import datetime, timedelta, timezone

from code.is_expired import is_expired


def test_naive_past():
    past = datetime.now() - timedelta(days=1)
    assert is_expired(past) is True


def test_naive_future():
    future = datetime.now() + timedelta(days=1)
    assert is_expired(future) is False


def test_aware_past():
    past = datetime.now(timezone.utc) - timedelta(days=1)
    assert is_expired(past) is True


def test_aware_future():
    future = datetime.now(timezone.utc) + timedelta(days=1)
    assert is_expired(future) is False
