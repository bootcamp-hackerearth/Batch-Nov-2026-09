from .shape import Shape
class Rectangle(Shape):
    def __init__(self, length, breadth):
        if length<= 0 or breadth<= 0:
            raise ValueError("Dimensions must be positive")
        self.l = length
        self.b = breadth
    def area(self):
        return self.l * self.b