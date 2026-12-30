"""Weighted mean of each group in a table."""


def weighted_means(data, value, weight, by):
    table = data.assign(_product=data[value] * data[weight])
    sums = table.groupby(by, as_index=False)[["_product", weight]].sum()
    sums["mean"] = sums["_product"] / sums[weight]
    return sums[[by, "mean"]]
