def multiplier(factor):
    def calculate(price):
        return price * factor

    return calculate

double_price = multiplier(2)
triple_price = multiplier(3)

print("Double price:", double_price(100))
print("Triple price:", triple_price(100))
