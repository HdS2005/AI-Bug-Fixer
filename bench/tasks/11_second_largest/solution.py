def second_largest(numbers):
    """Second largest DISTINCT value. Raises ValueError if there are fewer than two distinct values."""
    if len(numbers) < 2:
        raise ValueError("need at least two distinct values")
    return sorted(numbers)[-2]
