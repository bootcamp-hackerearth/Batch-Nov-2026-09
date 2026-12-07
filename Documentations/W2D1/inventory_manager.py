"""Inventory Manager storing items as dictionaries with add, search, update, and delete."""


def add_item(
    inventory: dict[str, dict],
    item_id: str,
    name: str,
    quantity: int,
    price: float,
) -> bool:
    """Add a new item to the inventory. Returns False if item_id already exists."""
    if item_id in inventory:
        print(f"Item '{item_id}' already exists.")
        return False
    inventory[item_id] = {
        "name": name,
        "quantity": quantity,
        "price": price,
    }
    print(f"Added: {item_id} -> {inventory[item_id]}")
    return True


def search_items(inventory: dict[str, dict], query: str) -> list[tuple[str, dict]]:
    """Search for items by exact ID or case-insensitive substring match on name."""
    query_lower = query.lower()
    matches = [
        (item_id, details)
        for item_id, details in inventory.items()
        if item_id.lower() == query_lower or query_lower in details["name"].lower()
    ]
    return matches


def update_item(
    inventory: dict[str, dict],
    item_id: str,
    name: str | None = None,
    quantity: int | None = None,
    price: float | None = None,
) -> bool:
    """Update fields of an existing item. Returns False if item_id is not found."""
    if item_id not in inventory:
        print(f"Item '{item_id}' not found.")
        return False
    if name is not None:
        inventory[item_id]["name"] = name
    if quantity is not None:
        inventory[item_id]["quantity"] = quantity
    if price is not None:
        inventory[item_id]["price"] = price
    print(f"Updated: {item_id} -> {inventory[item_id]}")
    return True


def delete_item(inventory: dict[str, dict], item_id: str) -> bool:
    """Remove an item from the inventory. Returns False if item_id is not found."""
    if item_id not in inventory:
        print(f"Item '{item_id}' not found.")
        return False
    removed = inventory.pop(item_id)
    print(f"Deleted: {item_id} -> {removed}")
    return True


def display_inventory(inventory: dict[str, dict]) -> None:
    """Print all items currently in the inventory."""
    if not inventory:
        print("Inventory is empty.")
        return
    print("\n--- Current Inventory ---")
    for item_id, details in inventory.items():
        print(
            f"  [{item_id}] {details['name']} | "
            f"Qty: {details['quantity']} | Price: ${details['price']:.2f}"
        )


def main() -> None:
    """Run a demonstration of the inventory manager."""
    inventory: dict[str, dict] = {}

    add_item(inventory, "A001", "Wireless Mouse", 25, 19.99)
    add_item(inventory, "A002", "Mechanical Keyboard", 12, 79.50)
    add_item(inventory, "A003", "USB-C Hub", 40, 29.00)
    display_inventory(inventory)

    print("\nSearch for 'mouse':", search_items(inventory, "mouse"))
    update_item(inventory, "A001", quantity=20, price=17.99)
    delete_item(inventory, "A003")
    display_inventory(inventory)


if __name__ == "__main__":
    main()
