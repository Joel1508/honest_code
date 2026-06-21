from code.average import average


def test_average_typical():
    assert average([1, 2, 3]) == 2


def test_average_singleton():
    assert average([10]) == 10


def test_average_zero_mean():
    assert average([-5, 5]) == 0


def test_average_empty():
    assert average([]) == 0
