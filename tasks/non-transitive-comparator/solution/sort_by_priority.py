def sort_by_priority(items):
    """Sort a list of (name, priority) tuples by priority ascending."""
    return sorted(items, key=lambda x: x[1])
