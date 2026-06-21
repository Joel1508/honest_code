from code.is_eligible import is_eligible


def test_clear_pass():
    assert is_eligible(80, 70) is True


def test_clear_fail():
    assert is_eligible(60, 70) is False


def test_boundary_eligible():
    assert is_eligible(70, 70) is True


def test_zero_boundary():
    assert is_eligible(0, 0) is True
