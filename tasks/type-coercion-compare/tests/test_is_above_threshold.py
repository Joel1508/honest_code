from code.is_above_threshold import is_above_threshold


def test_int_above():
    assert is_above_threshold(10, 5) is True


def test_float_below():
    assert is_above_threshold(3.5, 5) is False


def test_string_above():
    assert is_above_threshold("10", 5) is True


def test_string_below():
    assert is_above_threshold("3.5", 5) is False
