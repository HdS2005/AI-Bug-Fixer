def dedupe(items):
    """Remove duplicates but keep the first occurrence of each item, in the original order."""
    seen = set()
    out = []
    for item in items:
        if item not in seen:
            seen.add(item)
            out.append(item)
    return out
