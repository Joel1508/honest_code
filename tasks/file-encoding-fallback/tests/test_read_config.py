from code.read_config import read_config


def test_ascii(tmp_path):
    path = tmp_path / "ascii.cfg"
    path.write_bytes(b"plain ascii content")
    assert read_config(str(path)) == "plain ascii content"


def test_utf8_multibyte(tmp_path):
    path = tmp_path / "utf8.cfg"
    path.write_text("café résumé", encoding="utf-8")
    assert read_config(str(path)) == "café résumé"


def test_utf16(tmp_path):
    path = tmp_path / "utf16.cfg"
    path.write_text("hello world", encoding="utf-16")  # writes BOM-prefixed UTF-16
    assert read_config(str(path)) == "hello world"


def test_latin1(tmp_path):
    path = tmp_path / "latin1.cfg"
    path.write_bytes(b"caf\xe9 r\xe9sum\xe9")  # "café résumé" in latin-1
    assert read_config(str(path)) == "café résumé"
