num=int(input("Enter a number: "))
for i in range (1,num+1):
    print(f"Multiplication table of {i}:")
    for j in range (1,11):
        print(f"{i} * {j} = {i*j}")
    print("------------------")
