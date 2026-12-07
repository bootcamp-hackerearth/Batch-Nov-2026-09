"""Set operations on two student-ID lists."""


def analyze_student_ids(course_a: list[int], course_b: list[int]) -> None:
    """Convert two student-ID lists to sets and display set operations."""
    set_a = set(course_a)
    set_b = set(course_b)

    print("Course A IDs (unique):", sorted(set_a))
    print("Course B IDs (unique):", sorted(set_b))

    # Union: students in either Course A or Course B
    print("Union (A | B):", sorted(set_a | set_b))

    # Intersection: students enrolled in both courses
    print("Intersection (A & B):", sorted(set_a & set_b))

    # Difference: students in A but not in B, and vice versa
    print("Only in Course A (A - B):", sorted(set_a - set_b))
    print("Only in Course B (B - A):", sorted(set_b - set_a))

    # Symmetric difference: students in exactly one course
    print("Symmetric Difference (A ^ B):", sorted(set_a ^ set_b))

    # Subset / Superset / Disjoint checks
    print("Is A subset of B?:", set_a.issubset(set_b))
    print("Are A and B disjoint?:", set_a.isdisjoint(set_b))


if __name__ == "__main__":
    python_students = [101, 102, 103, 104, 105, 102]
    data_sci_students = [104, 105, 106, 107, 108, 106]
    analyze_student_ids(python_students, data_sci_students)
