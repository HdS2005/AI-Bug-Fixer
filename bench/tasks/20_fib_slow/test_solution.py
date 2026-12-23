import pytest
from solution import fib

def test_small():
    assert [fib(i) for i in range(8)] == [0, 1, 1, 2, 3, 5, 8, 13]

def test_large_is_fast():
    assert fib(60) == 1548008755920

def test_negative():
    with pytest.raises(ValueError):
        fib(-1)
