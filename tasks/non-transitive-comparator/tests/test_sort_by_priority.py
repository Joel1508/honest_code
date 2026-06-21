from code.sort_by_priority import sort_by_priority


def test_three_unsorted():
    assert sort_by_priority([("a", 3), ("b", 1), ("c", 2)]) == [("b", 1), ("c", 2), ("a", 3)]


def test_lex_inverts_priority():
    assert sort_by_priority([("zebra", 1), ("apple", 2)]) == [("zebra", 1), ("apple", 2)]


def test_empty():
    assert sort_by_priority([]) == []


def test_single_element():
    assert sort_by_priority([("only", 5)]) == [("only", 5)]
