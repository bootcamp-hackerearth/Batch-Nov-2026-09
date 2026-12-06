from collections import namedtuple
Student = namedtuple("Student", ["name", "mark"])

students = [
    Student("Alice", 81),
    Student("Bob", 90),
    Student("Charlie", 75),
    Student("David", 90),
    Student("Emma", 88)
]

leaderboard = sorted(students,key=lambda student: student.mark,reverse=True)
print("LEADERBOARD")
for rank, student in enumerate(leaderboard, start=1):
    print(rank, student.name, student.mark)