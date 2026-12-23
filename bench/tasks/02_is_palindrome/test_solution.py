from solution import is_palindrome

def test_simple():
    assert is_palindrome("racecar")
    assert not is_palindrome("hello")

def test_ignores_case_and_punctuation():
    assert is_palindrome("A man, a plan, a canal: Panama")

def test_empty_and_symbols():
    assert is_palindrome("")
    assert is_palindrome("!!")
