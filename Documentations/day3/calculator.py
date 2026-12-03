num1=float(input("Enter the digit: "))
op=str(input("Enter the operator: "))
num2=float(input("Enter the digit: "))

if op=="+":
    print(num1+num2)
elif op=="*":
    print(num1*num2)
elif op=="/":
    if num2==0:
        print("Division by zero is restricted!")
    else:
        print(num1/num2)
elif op=="-":
    print(num1-num2)
else:
    print("Invalid operator!")