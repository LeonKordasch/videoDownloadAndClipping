"""Validate VCA measurements before aggregation."""

from math import isfinite


def measurements(row):
    values = tuple(float(row[key]) for key in ("E", "h", "L"))
    if not all(map(isfinite, values)):
        raise ValueError("non-finite measurement")
    return values
