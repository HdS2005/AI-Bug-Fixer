from solution import remove_evens

def test_consecutive_evens():
    assert remove_evens([2, 4, 6, 1]) == [1]

def test_input_unchanged():
    data = [1, 2, 3, 4]
    result = remove_evens(data)
    assert result == [1, 3]
    assert data == [1, 2, 3, 4]

def test_all_odd():
    assert remove_evens([1, 3]) == [1, 3]
