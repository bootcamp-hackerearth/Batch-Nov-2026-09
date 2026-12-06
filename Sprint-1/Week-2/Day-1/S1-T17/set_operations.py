students_a = [101, 102, 103, 104]
students_b = [103, 104, 105, 106]

a = set(students_a)
b = set(students_b)

print("Union:", a | b)
print("Intersection:", a & b)
print("Difference:", a - b)
print("Symmetric Difference:", a ^ b)