import pytest
from solution import factorial

def test_zero():
    assert factorial(0) == 1

def test_small():
    assert factorial(1) == 1
    assert factorial(5) == 120

def test_negative():
    with pytest.raises(ValueError):
        factorial(-1)
