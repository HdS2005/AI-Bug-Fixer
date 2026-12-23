from solution import word_count

def test_case_insensitive():
    assert word_count("The the THE") == {"the": 3}

def test_extra_whitespace():
    assert word_count("a  b\n c\t a") == {"a": 2, "b": 1, "c": 1}

def test_empty():
    assert word_count("") == {}
