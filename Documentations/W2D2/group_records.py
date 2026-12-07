"""Group records by a key using collections.defaultdict(list)."""

from collections import defaultdict


def group_by_department(records: list[tuple[str, str]]) -> dict[str, list[str]]:
    """Group (name, department) records into a dict mapping department -> list of names."""
    grouped: defaultdict[str, list[str]] = defaultdict(list)
    for name, department in records:
        grouped[department].append(name)
    return dict(grouped)


def main() -> None:
    """Demonstrate grouping employee records by department."""
    employees = [
        ("Alice", "Engineering"),
        ("Bob", "Marketing"),
        ("Charlie", "Engineering"),
        ("Diana", "Sales"),
        ("Eve", "Marketing"),
        ("Frank", "Engineering"),
    ]

    grouped = group_by_department(employees)
    print("Grouped employees by department:")
    for dept, members in sorted(grouped.items()):
        print(f"  {dept}: {members}")


if __name__ == "__main__":
    main()
