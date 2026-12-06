#Comprehension exercises
#1. Create a list of numbers from 1-10 using list comprehension
number = [x for x in range(1, 11)]
print(number)

#2.Create a list of even nubers
number=[x*2 for x in range (2,11,2)]
print(number)

#3.Convert names to proper title
name=["annie","benny","catherine","daniel","eliza"]
proper_name=[nm.title() for nm in name]

#4.Filter strings by length(5)
name=["annie","benny","catherine","daniel","eliza","elizabeth"]
filtered=[x for x in name if len(x)>5]
print(filtered)

#5.replace values in list
number=[-1,2,-3,4,-5,6]
replaced=[x if x>=0 else 0 for x in number]
print(replaced)

#6.create dictionary of numbers and their squares
square= {x: x**2 for x in range(1, 6)}
print(square)

#7.set comprehension to get unique characters
s="malayalam"
unique_s={x for x in s}
print(unique_s)

#8.convert a 2D matrix to 1D
matrix_2d = [[1, 2, 3], [4, 5, 6],[7, 8, 9]]
matrix_1d=[x for row in matrix_2d
           for x in row]
print(matrix_1d)

#9. filter out students who passed
students={"annie":70,"benny":60,"catherine":64,"daniel":80,"eliza":85}
passed={x:marks for x,marks in students.items() if marks>=65}
print("Passed candidates:",passed.keys())

#10. find common numbers
s1={1,2,3,4,5,6,7,8,9}
s2={1,3,5,7,9,11,13}
common={x for x in s1 if x in s2}
print("common numbers:",common)