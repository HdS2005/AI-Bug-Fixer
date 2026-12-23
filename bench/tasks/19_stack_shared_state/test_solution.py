import pytest
from solution import Stack

def test_lifo():
    s = Stack()
    s.push(1)
    s.push(2)
    assert s.pop() == 2
    assert s.pop() == 1

def test_instances_are_independent():
    a, b = Stack(), Stack()
    a.push("x")
    assert len(a) == 1
    assert len(b) == 0

def test_empty_pop():
    with pytest.raises(IndexError):
        Stack().pop()
