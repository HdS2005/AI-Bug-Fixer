from solution import binary_search

def test_found_everywhere():
    data = [1, 3, 5, 7, 9, 11]
    for i, v in enumerate(data):
        assert binary_search(data, v) == i

def test_single_element():
    assert binary_search([4], 4) == 0

def test_missing():
    assert binary_search([1, 3, 5], 4) == -1
    assert binary_search([], 1) == -1
