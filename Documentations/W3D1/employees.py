"""Employee hierarchy demonstrating inheritance, super(), method overriding, mixins, MRO, and polymorphism."""


class Employee:
    """Base employee class with name and base salary."""

    def __init__(self, name: str, base_salary: float) -> None:
        self.name = name
        self.base_salary = base_salary

    def calculate_salary(self) -> float:
        """Return the monthly/annual salary for the employee."""
        return self.base_salary

    def __repr__(self) -> str:
        return f"{self.__class__.__name__}(name={self.name!r}, salary={self.calculate_salary():.2f})"


class Manager(Employee):
    """Manager with a fixed bonus added to base salary."""

    def __init__(self, name: str, base_salary: float, bonus: float) -> None:
        super().__init__(name, base_salary)
        self.bonus = bonus

    def calculate_salary(self) -> float:
        return super().calculate_salary() + self.bonus


class Engineer(Employee):
    """Engineer with an overtime/tech allowance."""

    def __init__(self, name: str, base_salary: float, tech_allowance: float = 5000.0) -> None:
        super().__init__(name, base_salary)
        self.tech_allowance = tech_allowance

    def calculate_salary(self) -> float:
        return self.base_salary + self.tech_allowance


class Intern(Employee):
    """Intern paid a prorated stipend (50% of base salary)."""

    def __init__(self, name: str, base_salary: float, stipend_rate: float = 0.5) -> None:
        super().__init__(name, base_salary)
        self.stipend_rate = stipend_rate

    def calculate_salary(self) -> float:
        return self.base_salary * self.stipend_rate


class RemoteWorkMixin:
    """Mixin providing a remote work stipend."""

    remote_stipend: float = 1500.0

    def get_remote_stipend(self) -> float:
        """Return the remote work stipend."""
        return self.remote_stipend


class Consultant(Engineer, RemoteWorkMixin):
    """Consultant inheriting from Engineer and RemoteWorkMixin."""

    def __init__(
        self,
        name: str,
        base_salary: float,
        tech_allowance: float = 5000.0,
        project_fee: float = 3000.0,
    ) -> None:
        super().__init__(name, base_salary, tech_allowance)
        self.project_fee = project_fee

    def calculate_salary(self) -> float:
        return super().calculate_salary() + self.get_remote_stipend() + self.project_fee


def run_payroll(employees: list[Employee]) -> float:
    """Calculate and print payroll for any list of Employee instances."""
    total_payroll = 0.0
    print("=== Payroll Report ===")
    for emp in employees:
        pay = emp.calculate_salary()
        total_payroll += pay
        print(f"  {emp.name:<12} ({emp.__class__.__name__:<10}): ${pay:,.2f}")
    print(f"Total Payroll: ${total_payroll:,.2f}")
    return total_payroll


if __name__ == "__main__":
    print("Consultant MRO:")
    for cls in Consultant.__mro__:
        print(" ", cls)
    print()

    staff: list[Employee] = [
        Employee("Alice", 50000),
        Manager("Bob", 80000, bonus=15000),
        Engineer("Charlie", 70000, tech_allowance=6000),
        Intern("Diana", 40000),
        Consultant("Eve", 75000, tech_allowance=5000, project_fee=4000),
    ]
    run_payroll(staff)
