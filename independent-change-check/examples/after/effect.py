"""Cohen's d for two independent groups."""
from statistics import mean, variance


def cohen_d(a, b):
    pooled = (variance(a) + variance(b)) / 2
    return (mean(a) - mean(b)) / pooled ** 0.5
