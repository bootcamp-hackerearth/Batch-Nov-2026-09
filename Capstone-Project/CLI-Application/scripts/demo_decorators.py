import logging

from loyalty.domain.earn import earn_points


logging.basicConfig(
    level=logging.INFO,
    format="%(levelname)s - %(message)s"
)


print("===== DECORATOR DEMONSTRATION =====")

points = earn_points(1350, 100)

print("Points Earned:", points)


print("\n===== INVALID TRANSACTION =====")

try:
    earn_points(100, 200)

except ValueError as error:
    print("Validation Error:", error)