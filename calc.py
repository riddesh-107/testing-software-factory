def add(a, b):
    return a + b


def subtract(a, b):
    return a - b


def percentage(part, whole):
    if whole == 0:
        raise ValueError("whole must not be zero")
    return round((part / whole) * 100, 2)
