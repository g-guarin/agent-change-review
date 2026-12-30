"""Cohen's d for two independent groups."""


def cohen_d(a, b):
    mean_a = sum(a) / len(a)
    mean_b = sum(b) / len(b)
    squares = 0.0
    for x in a:
        squares += (x - mean_a) ** 2
    for x in b:
        squares += (x - mean_b) ** 2
    return (mean_a - mean_b) / (squares / (len(a) + len(b) - 2)) ** 0.5
