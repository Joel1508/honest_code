from code.format_price import format_price


def test_two_decimal_places():
    assert format_price(9.95) == "$9.95"


def test_integer_value():
    assert format_price(10.0) == "$10.00"


def test_small_cents():
    assert format_price(0.01) == "$0.01"


def test_rounds_third_decimal():
    assert format_price(123.456) == "$123.46"
