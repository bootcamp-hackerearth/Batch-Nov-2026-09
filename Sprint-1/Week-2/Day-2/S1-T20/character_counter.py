from collections import Counter

text = input("Enter a word: ")

result = Counter(text.lower())

for character, count in result.items():
    print(character, ":", count)