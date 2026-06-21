def remove_expired(items):
    """Remove items from the list in-place where item['expired'] is True. Returns items."""
    for item in items:
        if item["expired"]:
            items.remove(item)
    return items
