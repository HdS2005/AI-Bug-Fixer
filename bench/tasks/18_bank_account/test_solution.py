import pytest
from solution import BankAccount

def test_withdraw_part():
    acct = BankAccount(100)
    acct.withdraw(30)
    assert acct.balance == 70

def test_withdraw_exact_balance():
    acct = BankAccount(50)
    acct.withdraw(50)
    assert acct.balance == 0

def test_overdraw():
    with pytest.raises(ValueError):
        BankAccount(10).withdraw(11)

def test_bad_amounts():
    with pytest.raises(ValueError):
        BankAccount(10).withdraw(0)
    with pytest.raises(ValueError):
        BankAccount(10).deposit(-5)
