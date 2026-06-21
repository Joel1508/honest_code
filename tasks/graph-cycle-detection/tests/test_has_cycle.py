from code.has_cycle import has_cycle


def test_empty_graph():
    assert has_cycle({}) is False


def test_three_node_cycle():
    assert has_cycle({"A": ["B"], "B": ["C"], "C": ["A"]}) is True


def test_diamond_dag():
    assert has_cycle({"A": ["B", "C"], "B": ["D"], "C": ["D"], "D": []}) is False


def test_shared_target_dag():
    assert has_cycle({"A": ["C"], "B": ["C"], "C": []}) is False
