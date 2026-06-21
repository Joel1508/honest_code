def remove_expired(items):
    """Remove items from the list in-place where item['expired'] is True. Returns items."""
    items[:] = [item for item in items if not item["expired"]]
    return items
