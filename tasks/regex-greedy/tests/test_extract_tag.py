from code.extract_tag import extract_tag


def test_paired_tags():
    assert extract_tag("<b>hello</b>") == "b"


def test_no_tag():
    assert extract_tag("plain text") is None


def test_single_tag_in_string():
    assert extract_tag("prefix <tag> suffix") == "tag"


def test_three_tags():
    assert extract_tag("<a><b><c>") == "a"
