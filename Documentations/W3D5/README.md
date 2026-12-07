# W3D5 — CLI, Custom Exceptions & Pytest Suite

## Overview
This project demonstrates:
- `BankAccount` with a read-only `@property` balance and custom exceptions (`InsufficientFundsError`, `InvalidAmountError`)
- A `calculate(a, op, b)` CLI helper
- A `pytest` test suite using `@pytest.fixture`, `@pytest.mark.parametrize`, and `pytest.raises`

## Running Tests
```bash
pytest -v
```

---

## 10-Minute Demo Outline
1. **Minutes 0–2:** Show project structure and explain `BankAccount` encapsulation (`_balance` + `@property`).
2. **Minutes 2–4:** Walk through custom exceptions (`InvalidAmountError`, `InsufficientFundsError`) and why they are clearer than generic errors.
3. **Minutes 4–7:** Open `test_cli.py` and explain `@pytest.fixture`, `@pytest.mark.parametrize`, and `pytest.raises`.
4. **Minutes 7–9:** Run `pytest -v` live in the terminal and show all tests passing.
5. **Minutes 9–10:** Summarize key takeaways and open for questions.

---

## Five Viva Answers

1. **Why use `@property` for `balance` instead of a public attribute?**
   It enforces read-only access from outside the class so `balance` can only be modified through validated `deposit()` and `withdraw()` methods.

2. **What is the purpose of a `@pytest.fixture`?**
   Fixtures provide reusable, isolated setup state (like `funded_account`) for tests, avoiding duplicate setup code.

3. **When should you use `@pytest.mark.parametrize`?**
   When testing the same function or logic against multiple input/output combinations without writing repetitive test functions.

4. **How does `pytest.raises` work?**
   It acts as a context manager that passes only if the expected exception type is raised inside the `with` block, failing the test otherwise.

5. **Why create custom exceptions like `InsufficientFundsError`?**
   Custom exceptions make error handling explicit, self-documenting, and allow callers to catch specific domain failures without catching unrelated `ValueError` or `Exception` instances.
