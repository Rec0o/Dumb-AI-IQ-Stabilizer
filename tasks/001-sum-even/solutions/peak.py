def sum_even(values):
    total = 0
    for value in values:
        if type(value) is not int:
            raise TypeError(f"expected int, got {type(value).__name__}")
        if value % 2 == 0:
            total += value
    return total
