def flatten(nested):
    """Flatten arbitrarily nested lists into one flat list."""
    out = []
    for item in nested:
        if isinstance(item, list):
            out.extend(item)
        else:
            out.append(item)
    return out
