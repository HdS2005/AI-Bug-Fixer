def second_largest(numbers):
    """Second largest DISTINCT value. Raises ValueError if there are fewer than two distinct values."""
    distinct = sorted(set(numbers))
    if len(distinct) < 2:
        raise ValueError("need at least two distinct values")
    return distinct[-2]
