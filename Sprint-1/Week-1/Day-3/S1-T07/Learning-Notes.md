#  Python Setup, Variables & Data Types



## 1  Objective

To understand Python setup, variables, data types, operators, input and output, and conditional statements before starting hands-on implementation.

## 3.  Introduction

-Python is a high level Programming Language 
-It acts as both compiler and Intrepter


## 4. Development Tools
-Install Python 
-Vscode
-Powershell

### Basic Python Commands
Python --Version
python filename.py //To cretate the python file

## 6. Variables and Data Types
Diffrent types of Data Types
-int Integer
-float Floating values
-char Charecter single Charecter
-String Group of Charecters
-Boolean 0 0r 1 True or False


### Checking Data Types

```python
points = 500

print(type(points))
```

Expected output:

```text
<class 'int'>
```

## 7. Variable Naming Rules

- Variable names can contain letters, numbers and underscores.
- Variable names cannot begin with a number.
- Python keywords cannot be used as variable names.
- Variable names are case-sensitive.
- Meaningful names improve code readability.

Examples:

```python
member_id = "M001"
available_points = 500
coupon_value = 20
```

## 8. Type Conversion

Type conversion is used to convert a value from one data type to another.

```python
points_text = "500"
points = int(points_text)

print(points)
```

Common conversion functions:

| Function | Purpose |
|---|---|
| int() | Converts a suitable value to an integer |
| float() | Converts a suitable value to a floating-point number |
| str() | Converts a value to a string |
| bool() | Converts a value to a Boolean |

Type conversion is useful because input() returns a string even when the user enters a number.

## 9. Python Operators

### Arithmetic Operators

| Operator | Purpose |
|---|---|
| + | Addition |
| - | Subtraction |
| * | Multiplication |
| / | Division |
| // | Floor division |
| % | Remainder |
| ** | Exponentiation |

### Comparison Operators

| Operator | Purpose |
|---|---|
| == | Equal to |
| != | Not equal to |
| > | Greater than |
| < | Less than |
| >= | Greater than or equal to |
| <= | Less than or equal to |

### Logical Operators

| Operator | Purpose |
|---|---|
| and | Both conditions must be true |
| or | At least one condition must be true |
| not | Reverses the truth value |

## 10. Conditional Statements

Python uses if, elif and else statements to make decisions.

```python
earned_points = 6000

if earned_points >= 20000:
    print("Platinum")
elif earned_points >= 5000:
    print("Gold")
else:
    print("Silver")
```

Expected output:

```text
Gold
```

This is a simplified learning example that assumes the points were earned within the last 12 months.

## 11. Practical Example from RET-CP-03

### Loyalty Points Redemption Value

Each loyalty point is worth INR 0.25, according to business rule R-02.

```python
available_points = 500
redeem_points = 200
POINT_VALUE_INR = 0.25

discount = redeem_points * POINT_VALUE_INR
remaining_points = available_points - redeem_points

print("Discount:", discount)
print("Remaining points:", remaining_points)
```

Expected output:

```text
Discount: 50.0
Remaining points: 300
```

This example demonstrates how variables, integer values, floating-point values, constants and arithmetic operators can be used in RET-CP-03.

The example demonstrates calculation only. Full redemption validation and FIFO processing will be implemented in later tasks.

## 12. My Understanding

1. Python is used to develop the business logic of the loyalty application.
2. Variables refer to values such as customer points, coupon values and membership tiers.
3. Data types help Python perform appropriate operations on different values.
4. Operators help calculate rewards and compare business conditions.
5. Conditional statements help the application make decisions based on business rules.

## 13. Doubts and Clarifications

**Doubt 1:** What is the difference between int and float?

**Clarification:** int represents whole numbers, while float represents floating-point numbers that can contain decimal values.

**Doubt 2:** Why do we use type conversion with input()?

**Clarification:** The input() function returns text. Conversion is required when performing numerical calculations.

**Doubt 3:** What is the difference between a variable and a constant?

**Clarification:** A variable can refer to different values during programme execution. A constant represents a value intended to remain unchanged. Python uses uppercase names as a convention for constants.

**Pod or trainer discussion:** Pending actual discussion.

## 14. Application in RET-CP-03

Python fundamentals will be used to:

- Store loyalty member information.
- Calculate earned and redeemed points.
- Represent coupon values and stacking permissions.
- Evaluate membership tier conditions.
- Store campaign budget settings.
- Validate user inputs.
- Display results through the CLI application.

The configuration values required by the project will be organised in config.py during S1-T09.

## 15. Repository Details

**Repository:** Batch-Nov-2026-09

**Individual Branch:** Batch-Nov-2026-09_Bhuvaneshwari_V

## 16. Learning Outcome

I learned how Python variables, data types, operators and conditional statements support basic programme development. These concepts provide the foundation for implementing the RET-CP-03 loyalty programme and coupon redemption business rules.