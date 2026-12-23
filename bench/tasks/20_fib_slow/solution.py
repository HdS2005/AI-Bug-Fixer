def fib(n):
    """n-th Fibonacci number (fib(0) = 0, fib(1) = 1)."""
    if n < 0:
        raise ValueError("n must be >= 0")
    if n < 2:
        return n
    return fib(n - 1) + fib(n - 2)
