items = [
    ("Wireless Mouse", 2, 799.00),
    ("Mechanical Keyboard", 1, 3499.50),
    ("USB-C Hub", 3, 1250.00),
]

print(f"{'Item':<22} {'Qty':>5} {'Unit Price':>12} {'Total':>12}")
print("-" * 54)

grand_total = 0.0
for name, qty, price in items:
    total = qty * price
    grand_total += total
    print(f"{name:<22} {qty:>5} {price:>12.2f} {total:>12.2f}")

print("-" * 54)
print(f"{'Grand Total':<41} {grand_total:>12.2f}")