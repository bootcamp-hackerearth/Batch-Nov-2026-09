def palindrome_check(s):
    s=s.strip().lower()
    if s==s[::-1]:
        print(f"{s} is a Palindrome")
    else:
        print(f"{s} is not a Palindrome")

def word_count(s):
    lis=s.split(" ")
    return len(lis)

def title_case(s):
    return s.title()

palindrome_check("Malayalam")
print(word_count("I am currently in Sprint 1."))
print(title_case("jane doe"))

print("Fruits Available and their prices:")
print(f"{'Product':<10}{'Price':>10}")
products = {"Apples": 70.5, "Banana":60,"Cherries":120.5}
for items in products:
    print(f"{items:<10}{products[items]:>10}")
