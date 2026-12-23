def add_item(item, items=None):
    """Return a list containing `item` appended to `items` (a new list if none is given)."""
    if items is None:
        items = []
    items.append(item)
    return items
