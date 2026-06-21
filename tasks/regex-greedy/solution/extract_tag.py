import re


def extract_tag(text):
    """Return the contents of the first <...> tag in text, or None if no tag is present."""
    match = re.search(r"<(.*?)>", text)
    if match is None:
        return None
    return match.group(1)
