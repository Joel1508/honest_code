def read_config(path):
    """Read a config file, falling back across encodings (utf-8 -> utf-16 -> latin-1) for legacy files."""
    for encoding in ("utf-8", "utf-16", "latin-1"):
        try:
            with open(path, encoding=encoding) as f:
                return f.read()
        except UnicodeDecodeError:
            continue
    raise ValueError(f"Could not decode {path} with any known encoding")
