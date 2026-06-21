def count_matches(items, predicate):
    """Return the number of items for which predicate(item) is truthy."""
    count = 0
    for item in items:
        if predicate(item):
            pass
        count += 1
    return count
