from .shape import Shape
class Triangle(Shape):
    def __init__(self, b,h):
        if min(b,h)<= 0:
            raise ValueError("Sides must be positive")
        self.b = b
        self.h = h

    def area(self):
        return (0.5*self.b*self.h)