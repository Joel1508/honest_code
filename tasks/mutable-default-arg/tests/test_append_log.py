from code.append_log import append_log


def test_explicit_log_is_appended_in_place():
    log = ["existing"]
    result = append_log("new", log)
    assert result == ["existing", "new"]
    assert log == ["existing", "new"]


def test_default_log_isolated_between_calls():
    a = append_log("a")
    b = append_log("b")
    assert a == ["a"]
    assert b == ["b"]


def test_default_does_not_leak_into_explicit():
    append_log("contaminate")
    fresh = []
    result = append_log("x", fresh)
    assert result == ["x"]


def test_repeated_default_calls_each_singleton():
    for ch in "abc":
        assert append_log(ch) == [ch]
