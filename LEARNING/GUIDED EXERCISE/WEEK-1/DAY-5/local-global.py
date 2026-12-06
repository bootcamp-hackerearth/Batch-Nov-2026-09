x=100
def print_x():
    x=10
    print("Value of x inside function:",x)
def update_globalx():
    global x
    print("Global x=",x)
    x=x+100
    print("Updated value of global x:",x)

def show_nonlocal():
    y="Hi Jane"
    def inside_fn():
        nonlocal y
        y="Bye Jane"
    inside_fn()
    print("y=",y)
    
print("Outside function, value of x:",x)
print_x()
update_globalx()
print("Showing non-local")
show_nonlocal()
