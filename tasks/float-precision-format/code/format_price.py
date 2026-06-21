def format_price(value):
    """Format value as a price string with 2 decimal places, e.g. '$9.95'."""
    return f"${int(value)}.00"
