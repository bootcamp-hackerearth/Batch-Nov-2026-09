def add(num1, num2):
    """Return the sum of two numbers."""
    return num1 + num2

def subtract(num1, num2):
    """Return the difference between two numbers."""
    return num1 - num2

def multiply(num1, num2):
    """Return the product of two numbers."""
    return num1 * num2

def divide(num1, num2):
    """Return the division result after checking for zero."""
    if num2 == 0:
        raise ZeroDivisionError("Cannot divide a number by zero!")
    return num1 / num2

def calculate(num1, num2, op):
    """Perform a mathematical operation based on the operator."""
    match op:
        case "+":
            return add(num1, num2)
        case "-":
            return subtract(num1, num2)
        case "*":
            return multiply(num1, num2)
        case "/":
            return divide(num1, num2)
        case _:
            raise ValueError("Invalid operator!")


num1 = int(input("Enter a number: "))
num2 = int(input("Enter a second number: "))
op = input("Enter operation (+, -, *, /): ").strip()
try:
    result = calculate(num1, num2, op)
    print(f"{num1}{op}{num2}= {result:.2f}")
except ValueError as error:
    print(error)

except ZeroDivisionError as error:
    print(error)





