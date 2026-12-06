from collections import Counter
my_file=r"d:\ust-training\Batch-Nov-2026-09\LEARNING\GUIDED EXERCISE\WEEK-2\DAY-2\sample.txt"
with open(my_file, "r") as file:
    text = file.read().lower()
words=text.split()
word_count = Counter(words)
print("Word Frequencies:")
for word, count in word_count.items():
    print(word, ":", count)