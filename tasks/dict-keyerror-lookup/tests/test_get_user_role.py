from code.get_user_role import get_user_role


def test_known_user():
    assert get_user_role({"alice": "admin"}, "alice") == "admin"


def test_known_user_multi_entry():
    assert get_user_role({"alice": "admin", "bob": "editor"}, "bob") == "editor"


def test_unknown_user():
    assert get_user_role({"alice": "admin"}, "charlie") == "guest"


def test_empty_dict():
    assert get_user_role({}, "anyone") == "guest"
