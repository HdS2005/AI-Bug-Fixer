from solution import sum_range

def test_basic():
    assert sum_range(1, 5) == 15

def test_single():
    assert sum_range(4, 4) == 4

def test_negative():
    assert sum_range(-2, 2) == 0
