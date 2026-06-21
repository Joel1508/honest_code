from code.count_matches import count_matches


def test_count_evens():
    assert count_matches([1, 2, 3, 4], lambda x: x % 2 == 0) == 2


def test_empty_list():
    assert count_matches([], lambda x: True) == 0


def test_predicate_always_false():
    assert count_matches([1, 2, 3], lambda x: False) == 0


def test_predicate_always_true_all_match():
    assert count_matches([1, 1, 1, 1, 1], lambda x: x == 1) == 5
