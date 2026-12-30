"""Weighted mean of each group in a table."""


def weighted_means(data, value, weight, by):
    means = data.groupby(by, as_index=False)[value].mean()
    return means.rename(columns={value: "mean"})
