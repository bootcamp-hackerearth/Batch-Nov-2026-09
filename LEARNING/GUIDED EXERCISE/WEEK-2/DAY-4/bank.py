class BankAccount:
    count=1
    def __init__(self,name,bal=100):
        self.id=BankAccount.count
        self.name=name
        self.balance=bal
        self.history=[f"Create:{bal}"]
        BankAccount.count+=1
        
    def deposit(self,amt):
        self.balance+=amt
        self.history.append(f"Deposit:{amt}")
        print("Amount deposited")

    def withdraw(self,amt):
        if amt>self.balance:
            raise ValueError("Balance Not Sufficient")
        else:
            self.balance-=amt
            self.history.append(f"Withdraw:{amt}")
            print("Money successfully withdrawn")

    def show_history(self):
        print("TRANSACTION HISTORY")
        for entry in self.history:
            print(entry)

test_account = BankAccount("John", 1000)
assert test_account.balance == 1000
test_account.deposit(500)
assert test_account.balance == 1500
test_account.withdraw(300)
assert test_account.balance == 1200
try:
    test_account.withdraw(2000)

except ValueError as e:
    assert str(e) == "Balance Not Sufficient"
assert test_account.balance == 1200
assert len(test_account.history) == 3
print("All tests passed!")
    
