num1=int(input("Enter a number: "))
num2=int(input("Enter a second number: "))
op=input("Enter operation: ")
match op:
    case '+':
        print(f"{num1} + {num2} = {num1+num2}")
    case '-':
            print(f"{num1} - {num2} = {num1-num2}")
    case '*':
            print(f"{num1}*{num2}= {num1*num2}")
    case '/':
            if num2==0:
                  print("Cannot divide a number by 0!")
            else:
                  print(f"{num1}/{num2}= {(num1/num2):.2f}")
    case _:
            print("Invalid operator!")