"""10 Python Comprehension Exercises (List, Dict, Set, and Nested)."""

# 1. Squares of numbers from 1 to 10
squares = [x ** 2 for x in range(1, 11)]

# 2. Even numbers from 1 to 20
evens = [x for x in range(1, 21) if x % 2 == 0]

# 3. Uppercase words longer than 3 characters
words = ["hi", "python", "is", "awesome", "fun", "code"]
long_upper_words = [w.upper() for w in words if len(w) > 3]

# 4. Flatten a 2D matrix into a 1D list
matrix = [[1, 2, 3], [4, 5, 6], [7, 8, 9]]
flattened = [num for row in matrix for num in row]

# 5. Dictionary mapping numbers 1-5 to their cubes
cubes_dict = {x: x ** 3 for x in range(1, 6)}

# 6. Invert a dictionary (swap keys and values)
original = {"a": 1, "b": 2, "c": 3}
inverted = {v: k for k, v in original.items()}

# 7. Filter dictionary to keep only passing scores (>= 70)
scores = {"Alice": 85, "Bob": 62, "Charlie": 91, "Diana": 58}
passing = {name: score for name, score in scores.items() if score >= 70}

# 8. Set of unique vowels present in a sentence
sentence = "Python comprehensions are concise and readable"
vowels = {ch.lower() for ch in sentence if ch.lower() in "aeiou"}

# 9. Label numbers 1-6 as 'even' or 'odd' using a conditional expression
parity_labels = [f"{x}:{'even' if x % 2 == 0 else 'odd'}" for x in range(1, 7)]

# 10. Create a 3x3 multiplication table using nested list comprehension
mult_table = [[i * j for j in range(1, 4)] for i in range(1, 4)]


if __name__ == "__main__":
    print("1. Squares:", squares)
    print("2. Evens:", evens)
    print("3. Long upper words:", long_upper_words)
    print("4. Flattened:", flattened)
    print("5. Cubes dict:", cubes_dict)
    print("6. Inverted dict:", inverted)
    print("7. Passing scores:", passing)
    print("8. Unique vowels:", sorted(vowels))
    print("9. Parity labels:", parity_labels)
    print("10. 3x3 Mult table:", mult_table)
