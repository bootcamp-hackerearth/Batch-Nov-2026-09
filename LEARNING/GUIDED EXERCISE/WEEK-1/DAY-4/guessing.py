import random
random_number = random.randint(1, 100)
print("Welcome to the Number Guessing Game!")
for i in range(0,3):
    user_num = int(input(f"Enter a number between 1 and 100[ATTEMPT {i+1}]: "))
    if (user_num!=random_number and i==2):
        print("Better luck next time")
        break
    if user_num < random_number:
        print("Too low! Try again.")

    elif user_num > random_number:
        print("Too high! Try again.")

    else:
        print("Congratulations! You guessed it!")
        break