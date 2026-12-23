import pytest
from solution import second_largest

def test_plain():
    assert second_largest([1, 5, 3]) == 3

def test_duplicates_of_max():
    assert second_largest([5, 5, 3]) == 3

def test_all_same():
    with pytest.raises(ValueError):
        second_largest([2, 2, 2])

def test_too_short():
    with pytest.raises(ValueError):
        second_largest([1])
