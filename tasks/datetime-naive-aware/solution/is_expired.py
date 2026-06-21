from datetime import datetime


def is_expired(token_expiry):
    """Return True if token_expiry has passed. Supports both naive and aware datetimes."""
    return token_expiry < datetime.now(tz=token_expiry.tzinfo)
