"""Cohen's d for two independent groups."""
from statistics import mean, variance


def cohen_d(a, b):
    na, nb = len(a), len(b)
    pooled = ((na - 1) * variance(a) + (nb - 1) * variance(b)) / (na + nb - 2)
    return (mean(a) - mean(b)) / pooled ** 0.5
