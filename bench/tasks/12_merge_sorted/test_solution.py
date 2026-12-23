from solution import merge_sorted

def test_interleaved():
    assert merge_sorted([1, 4, 7], [2, 3, 9, 10]) == [1, 2, 3, 4, 7, 9, 10]

def test_one_empty():
    assert merge_sorted([], [1, 2]) == [1, 2]
    assert merge_sorted([1, 2], []) == [1, 2]

def test_duplicates():
    assert merge_sorted([1, 1], [1]) == [1, 1, 1]
