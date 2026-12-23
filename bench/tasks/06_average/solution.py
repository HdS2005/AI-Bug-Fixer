def average(numbers):
    """Arithmetic mean. Raises ValueError for an empty list."""
    if not numbers:
        raise ValueError("empty list")
    return sum(numbers) // len(numbers)
