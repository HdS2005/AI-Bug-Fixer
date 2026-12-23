from solution import title_case

def test_mixed_case():
    assert title_case("hello wORLD") == "Hello World"

def test_extra_spaces():
    assert title_case("  a   quick fox ") == "A Quick Fox"

def test_empty():
    assert title_case("") == ""
