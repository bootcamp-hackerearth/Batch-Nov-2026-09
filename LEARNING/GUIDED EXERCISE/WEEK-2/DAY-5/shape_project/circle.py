import math
from .shape import Shape
class Circle(Shape):
    def __init__(self, r):
        if r<= 0:
            raise ValueError("Radius must be positive")
        self.r = r
    def area(self):
        return math.pi * self.r ** 2