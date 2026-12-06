from collections import defaultdict
products = [
    ("Rice", "Grocery"),
    ("Shampoo", "Personal Care"),
    ("Milk", "Grocery"),
    ("Soap", "Personal Care"),
    ("Bread", "Bakery")
]
groups = defaultdict(list)

for product, category in products:
    groups[category].append(product)
print("Products and their categories")
for category, items in groups.items():
    print(category, ":", items)
