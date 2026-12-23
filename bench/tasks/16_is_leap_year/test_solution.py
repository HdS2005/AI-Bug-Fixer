from solution import is_leap_year

def test_regular():
    assert is_leap_year(2024)
    assert not is_leap_year(2023)

def test_centuries():
    assert not is_leap_year(1900)
    assert is_leap_year(2000)
