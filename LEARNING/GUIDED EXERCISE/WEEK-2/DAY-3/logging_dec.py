#logger fn
def logger(func):
    def wrapper(*args, **kwargs):
        print("Function started:", func.__name__)
        result = func(*args, **kwargs)
        print("Function completed:", func.__name__)
        return result
    return wrapper

@logger
def add(a,b):
    return (a+b)

print("20+50=",add(20, 50))
