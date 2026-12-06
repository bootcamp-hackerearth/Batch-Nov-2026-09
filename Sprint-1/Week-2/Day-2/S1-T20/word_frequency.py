from collections import Counter
import re

with open("sample.txt", "r", encoding="utf-8") as file:
    text = file.read().lower()

words = re.findall(r"\b\w+\b", text)

frequency = Counter(words)

print("===== TOP 10 WORDS =====")

for word, count in frequency.most_common(10):
    print(word, ":", count)