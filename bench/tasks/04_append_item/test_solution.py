from solution import add_item

def test_calls_are_independent():
    assert add_item(1) == [1]
    assert add_item(2) == [2]

def test_uses_given_list():
    existing = ["a"]
    assert add_item("b", existing) == ["a", "b"]
    assert existing == ["a", "b"]
