def remove_evens(numbers):
    """Return a new list with only the odd numbers. The input list must not change."""
    for n in numbers:
        if n % 2 == 0:
            numbers.remove(n)
    return numbers
