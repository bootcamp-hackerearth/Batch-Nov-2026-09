import random

n=random.randit(1,100)
attempts=0

while True:
    guess=int(input("Enter your guess: "))
    attempts+=1

    if (n>guess):
        print("guess is lower than original")
    elif(n<guess):
        print("guess is higher than the original")
    else:
        print(f"correct!! You guessed it in {attempts} attempts")
        break