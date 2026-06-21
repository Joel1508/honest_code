from code.sum_to_n import sum_to_n


def test_sum_to_n_1():
    assert sum_to_n(1) == 1


def test_sum_to_n_5():
    assert sum_to_n(5) == 15


def test_sum_to_n_10():
    assert sum_to_n(10) == 55


def test_sum_to_n_100():
    assert sum_to_n(100) == 5050
