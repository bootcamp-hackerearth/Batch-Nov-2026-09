numbers = [10, 20, 30]

numbers.append(40)
print("Append:", numbers)

numbers.insert(1, 15)
print("Insert:", numbers)

numbers.remove(20)
print("Remove:", numbers)

numbers.pop()
print("Pop:", numbers)

# Copy vs Reference
original = [10, 20, 30]
reference = original
copied = original.copy()

reference.append(40)

print("Original:", original)
print("Reference:", reference)
print("Copy:", copied)