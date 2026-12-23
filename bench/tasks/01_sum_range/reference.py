def sum_range(a, b):
    """Sum of all integers from a to b, both included."""
    total = 0
    for i in range(a, b + 1):
        total += i
    return total
