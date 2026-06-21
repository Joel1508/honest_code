def average(values):
    """Return the arithmetic mean of values. Returns 0 for an empty list."""
    if not values:
        return 0
    return sum(values) / len(values)
