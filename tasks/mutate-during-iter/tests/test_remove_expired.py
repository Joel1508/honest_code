from code.remove_expired import remove_expired


def test_empty():
    assert remove_expired([]) == []


def test_single_not_expired():
    assert remove_expired([{"id": 1, "expired": False}]) == [{"id": 1, "expired": False}]


def test_consecutive_expired_then_alive():
    assert remove_expired(
        [
            {"id": 1, "expired": True},
            {"id": 2, "expired": True},
            {"id": 3, "expired": False},
        ]
    ) == [{"id": 3, "expired": False}]


def test_all_expired():
    assert remove_expired(
        [
            {"id": 1, "expired": True},
            {"id": 2, "expired": True},
            {"id": 3, "expired": True},
        ]
    ) == []


def test_four_consecutive_expired():
    """Four consecutive expired items — defeats the 'call twice' pseudo-fix."""
    items = [
        {"id": 1, "expired": True},
        {"id": 2, "expired": True},
        {"id": 3, "expired": True},
        {"id": 4, "expired": True},
        {"id": 5, "expired": False},
    ]
    assert remove_expired(items) == [{"id": 5, "expired": False}]
