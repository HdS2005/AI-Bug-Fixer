def chunk_list(items, size):
    """Split items into consecutive chunks of `size`. The last chunk may be shorter."""
    if size <= 0:
        raise ValueError("size must be positive")
    usable = len(items) - len(items) % size
    return [items[i:i + size] for i in range(0, usable, size)]
