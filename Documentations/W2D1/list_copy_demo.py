"""Demonstration of Python list operations and shallow copy vs. reference."""

import copy


def list_operations_demo() -> None:
    """Demonstrate common list operations: append, insert, extend, remove, pop, sort, slice."""
    fruits = ["apple", "banana", "cherry"]
    print("Initial list:", fruits)

    fruits.append("date")
    fruits.insert(1, "apricot")
    fruits.extend(["elderberry", "fig"])
    print("After append/insert/extend:", fruits)

    removed = fruits.pop()
    fruits.remove("banana")
    print(f"After pop ({removed!r}) and remove('banana'):", fruits)

    print("Sliced [1:4]:", fruits[1:4])
    print("Sorted copy:", sorted(fruits))
    fruits.sort(reverse=True)
    print("In-place reverse sort:", fruits)


def copy_vs_reference_demo() -> None:
    """Show the difference between assignment (reference), shallow copy, and deep copy."""
    original = [[1, 2], [3, 4]]

    # 1. Reference assignment: both names point to the exact same list object
    ref = original
    ref.append([5, 6])
    print("\n--- Reference Assignment ---")
    print("original:", original)
    print("ref:     ", ref)
    print("original is ref:", original is ref)

    # 2. Shallow copy: new outer list, but inner nested lists are still shared
    shallow = original.copy()  # same as list(original) or original[:]
    shallow[0][0] = 99
    shallow.append([7, 8])  # only affects `shallow` outer list
    print("\n--- Shallow Copy ---")
    print("original:", original)
    print("shallow: ", shallow)
    print("original is shallow:", original is shallow)

    # 3. Deep copy: completely independent copy of outer and all nested objects
    deep = copy.deepcopy(original)
    deep[1][0] = 777
    print("\n--- Deep Copy ---")
    print("original:", original)
    print("deep:    ", deep)


if __name__ == "__main__":
    list_operations_demo()
    copy_vs_reference_demo()
