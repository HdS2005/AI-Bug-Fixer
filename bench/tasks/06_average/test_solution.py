import pytest
from solution import average

def test_exact():
    assert average([2, 4, 6]) == 4

def test_fraction():
    assert average([1, 2]) == 1.5

def test_empty():
    with pytest.raises(ValueError):
        average([])
