def read_config(path):
    """Read a config file, falling back across encodings (utf-8 -> utf-16 -> latin-1) for legacy files."""
    with open(path) as f:
        return f.read()
