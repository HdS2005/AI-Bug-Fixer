import pytest
from solution import chunk_list

def test_even_split():
    assert chunk_list([1, 2, 3, 4], 2) == [[1, 2], [3, 4]]

def test_remainder_kept():
    assert chunk_list([1, 2, 3, 4, 5], 2) == [[1, 2], [3, 4], [5]]

def test_smaller_than_size():
    assert chunk_list([1], 3) == [[1]]

def test_bad_size():
    with pytest.raises(ValueError):
        chunk_list([1], 0)
