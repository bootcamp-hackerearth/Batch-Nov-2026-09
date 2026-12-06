from collections import Counter
text = input("Enter a string: ")
char_count = Counter(text.lower())
print("\nCharacter frequencies:")
for char, count in char_count.items():
    if char == " ":
        print(f"Space: {count}")
    else:
        print(f"{char}: {count}")
print("\nMost common character:", char_count.most_common(1))
