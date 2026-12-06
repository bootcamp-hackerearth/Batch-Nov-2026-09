cart=["book","banana","pen"]
cart.append("knife")
print("cart after appending:",cart)
cart.insert(1,"apple")
print("cart after inserting at specific position:",cart)
cart.remove("book")
print("cart after removing item:",cart)

print(cart.pop(0),"removed from cart")
cart.sort()
print("Sorted cart items:",cart)

#copy v/s reference
cart2=cart
cart2.insert(1,"honey")
print("Cart 1:",cart)
print("Cart 2:",cart2)
print("Cart 1 = Cart 2 because both point to same list")

cart3=cart.copy()
cart3.append("socks")
print("Cart 1:",cart)
print("Cart 3:",cart3)
print("Cart 1 != Cart 3 because both are pointing to different lists")




