# Week 1 Quiz (20 Questions)

## Questions

1. What is the output of `type(42)` in Python?
   - A) `<class 'float'>`
   - B) `<class 'int'>`
   - C) `<class 'str'>`
   - D) `<class 'number'>`

2. Which of the following is a valid variable name in Python?
   - A) `2nd_value`
   - B) `my-var`
   - C) `_total_count`
   - D) `class`

3. What does `10 // 3` evaluate to?
   - A) `3.3333...`
   - B) `3`
   - C) `1`
   - D) `3.0`

4. Which data type is **immutable**?
   - A) `list`
   - B) `dict`
   - C) `set`
   - D) `tuple`

5. What is the result of `"Python"[1:4]`?
   - A) `"Pyt"`
   - B) `"yth"`
   - C) `"ytho"`
   - D) `"tho"`

6. How do you add an item to the end of a list `nums`?
   - A) `nums.add(5)`
   - B) `nums.insert(5)`
   - C) `nums.append(5)`
   - D) `nums.push(5)`

7. What does `bool([])` return?
   - A) `True`
   - B) `False`
   - C) `None`
   - D) `Error`

8. Which keyword is used to exit a `for` or `while` loop early?
   - A) `stop`
   - B) `exit`
   - C) `continue`
   - D) `break`

9. What does `continue` do inside a loop?
   - A) Terminates the entire program
   - B) Skips the rest of the current iteration and moves to the next
   - C) Restarts the loop from the first element
   - D) Exits the loop immediately

10. What is the output of `list(range(2, 10, 3))`?
    - A) `[2, 5, 8]`
    - B) `[2, 5, 8, 10]`
    - C) `[2, 3, 4, 5, 6, 7, 8, 9]`
    - D) `[3, 6, 9]`

11. How do you safely get a value from a dictionary `d` for key `"age"` without raising a `KeyError` if it is missing?
    - A) `d["age"]`
    - B) `d.find("age")`
    - C) `d.get("age")`
    - D) `d.fetch("age")`

12. What is a `set` in Python?
    - A) An ordered collection that allows duplicates
    - B) An unordered collection of unique elements
    - C) A key-value mapping
    - D) An immutable sequence

13. What does a function return if it has no `return` statement?
    - A) `0`
    - B) `False`
    - C) `""`
    - D) `None`

14. Where should a function's docstring be placed?
    - A) Above the `def` line as a `#` comment
    - B) As the first statement inside the function body, enclosed in triple quotes
    - C) At the end of the function after `return`
    - D) Inside the function's parameter list

15. Which keyword allows a function to modify a variable defined in the global (module) scope?
    - A) `nonlocal`
    - B) `outer`
    - C) `global`
    - D) `static`

16. Which keyword allows a nested function to modify a variable in its enclosing (non-global) function scope?
    - A) `global`
    - B) `nonlocal`
    - C) `enclosing`
    - D) `parent`

17. What does `[x * 2 for x in range(4)]` evaluate to?
    - A) `[0, 2, 4, 6]`
    - B) `[2, 4, 6, 8]`
    - C) `[0, 1, 2, 3]`
    - D) `(0, 2, 4, 6)`

18. Which comprehension creates a dictionary?
    - A) `[k: v for k, v in pairs]`
    - B) `(k: v for k, v in pairs)`
    - C) `{k: v for k, v in pairs}`
    - D) `<k: v for k, v in pairs>`

19. What is the difference between `==` and `is` in Python?
    - A) They are identical
    - B) `==` checks value equality; `is` checks object identity (same memory address)
    - C) `is` checks value equality; `==` checks object identity
    - D) `is` only works on numbers

20. What exception is raised when dividing a number by zero in Python?
    - A) `ValueError`
    - B) `ArithmeticError`
    - C) `ZeroDivisionError`
    - D) `TypeError`

---

## Answer Key

1. **B** (`<class 'int'>`)
2. **C** (`_total_count`)
3. **B** (`3`)
4. **D** (`tuple`)
5. **B** (`"yth"`)
6. **C** (`nums.append(5)`)
7. **B** (`False`)
8. **D** (`break`)
9. **B** (Skips the rest of the current iteration and moves to the next)
10. **A** (`[2, 5, 8]`)
11. **C** (`d.get("age")`)
12. **B** (An unordered collection of unique elements)
13. **D** (`None`)
14. **B** (As the first statement inside the function body, enclosed in triple quotes)
15. **C** (`global`)
16. **B** (`nonlocal`)
17. **A** (`[0, 2, 4, 6]`)
18. **C** (`{k: v for k, v in pairs}`)
19. **B** (`==` checks value equality; `is` checks object identity)
20. **C** (`ZeroDivisionError`)
