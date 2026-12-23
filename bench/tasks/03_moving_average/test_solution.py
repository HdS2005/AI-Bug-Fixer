import pytest
from solution import moving_average

def test_basic():
    assert moving_average([1, 2, 3, 4, 5], 3) == [2.0, 3.0, 4.0]

def test_window_equals_length():
    assert moving_average([2, 4], 2) == [3.0]

def test_window_too_big():
    assert moving_average([1, 2], 3) == []

def test_invalid_window():
    with pytest.raises(ValueError):
        moving_average([1, 2], 0)
