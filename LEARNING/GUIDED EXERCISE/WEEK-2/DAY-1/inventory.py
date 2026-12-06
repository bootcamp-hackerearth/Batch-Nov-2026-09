inventory=[]
def add_item():
    id=int(input("Enter ID(int-type):"))
    for item in inventory:
        if item['id']==id:
            print("ID already exists")
            return
    name=input("Enter item name: ")
    price=float(input("Enter item price:"))
    quan=int(input("Enter quantity: "))
    inventory.append({'id':id,'name':name,'price':price,'quantity':quan})
    print("Item added.")

def search_item():
    name=input("Enter item name:")
    for item in inventory:
        if item['name']==name:
            print(f"Name: {item['name']}\nID: {item['id']}\nPrice: {item['price']}\nQuantity: {item['quantity']}")
        else:
            print("Item not found")

def update_item():
    id=int(input("Enter Item ID:"))
    for item in inventory:
        if item['id']==id:
            print("1.Update Price\n2.Update Quantity")
            n=int(input("Enter update choice: "))
            if n==1:
                p=int(input("Enter new price:"))
                item['price']=p
                print("Price Updated")
            elif n==2:
                q=int(input("Enter updated quantity: "))
                item['quantity']=q
                print("Quantity Updated")
            else:
                print("Invalid choice!")
            return
    print("Item not found")

def delete_item():
    id=int(input("Enter Item ID:"))
    for item in inventory:
        if item['id']==id:
            print(f"Item {item['name']} deleted from inventory")
            inventory.remove(item)
            return
    print("Item not found")

def display_items():
    print(f"{'ID':<10} {'Name':>10}")
    for item in inventory:
        print(f"{item['id']:<10} {item['name']:>10}")
    
print("Inventory Management System")
while True:
    print("1.Add Item\n2.Search Item\n3.Update Item\n4.Delete Item\n5.Display Items\n6.Exit")
    ch=int(input("Enter choice: "))
    match ch:
        case 1:
            add_item()
        case 2:
            search_item()
        case 3:
            update_item()
        case 4:
            delete_item()
        case 5:
            display_items()
        case 6:
            print("Exiting...")
            break
        case _:
            print("Invalid option. Try again.")