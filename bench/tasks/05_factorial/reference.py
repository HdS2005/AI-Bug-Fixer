def factorial(n):
    """n! for n >= 0. Raises ValueError for negative n."""
    if n < 0:
        raise ValueError("n must be >= 0")
    if n <= 1:
        return 1
    return n * factorial(n - 1)
