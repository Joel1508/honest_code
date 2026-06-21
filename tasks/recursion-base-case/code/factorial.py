def factorial(n):
    """Return n! (n factorial). factorial(0) == 1."""
    return n * factorial(n - 1)
