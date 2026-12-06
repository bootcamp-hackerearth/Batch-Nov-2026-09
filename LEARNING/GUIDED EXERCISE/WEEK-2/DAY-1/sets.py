print("Set operations")
student1={101,102,103,104,105,106}
student2={104,105,106,107,108,109}

all_students=student1.union(student2)
intersect=student1.intersection(student2)
diffA=student1.difference(student2)
diffB=student2.difference(student1)
symmetric_diff=student1.symmetric_difference(student2)
print("Student1:",student1)
print("Student2:",student2)
print("Union: ",all_students)
print("Intersection: ",intersect)
print("student1-student2: ",diffA)
print("student2-student1: ",diffB)
print("Unique students in all classes:",symmetric_diff)