from loyalty.domain.earn import create_points_calculator


standard_calculator = create_points_calculator()


print("===== CLOSURE DEMONSTRATION =====")

amounts = [500, 1250, 2500, 99]

for amount in amounts:

    points = standard_calculator(amount)

    print(
        f"Purchase: Rs. {amount} | "
        f"Points Earned: {points}"
    )


print("\n===== CLOSURE INDEPENDENCE =====")

calculator1 = create_points_calculator(1)
calculator2 = create_points_calculator(2)

print("Rate 1 Calculator:", calculator1(1250))
print("Rate 2 Calculator:", calculator2(1250))
print("Rate 1 Again:", calculator1(1250))