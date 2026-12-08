class BankAccount:
    count=1
    def __init__(self,name,bal=100):
        self.id=BankAccount.count
        self.name=name
        self._balance=bal
        self.history=[f"Create:{bal}"]
        BankAccount.count+=1
    
    @property
    def balance(self):
        return self._balance
        
    def deposit(self,amt):
        self._balance+=amt
        self.history.append(f"Deposit:{amt}")
        print("Amount deposited")

    def withdraw(self,amt):
        if amt>self._balance:
            raise ValueError("Balance Not Sufficient")
        else:
            self._balance-=amt
            self.history.append(f"Withdraw:{amt}")

            print("Money successfully withdrawn")

    def show_history(self):
        print("TRANSACTION HISTORY")
        for entry in self.history:
            print(entry)

account = BankAccount("John", 1000)
assert account.balance == 1000
account.deposit(500)
assert account.balance == 1500
account.withdraw(300)
assert account.balance == 1200
try:
    account.withdraw(2000)
except ValueError as e:
    assert str(e) == "Balance Not Sufficient"
assert account.balance == 1200
assert len(account.history) == 3
try:
    account.balance=1234
except AttributeError as e:
    print("Balance is only readable")
print("All tests passed!")
    
