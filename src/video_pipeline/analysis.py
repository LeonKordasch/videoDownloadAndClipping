"""Compute per-video means without retaining all frame records."""

from .acquisition import frames
from .quality import measurements


def averages(path):
    count = 0
    energy = temporal = luminance = 0.0
    for line, row in frames(path):
        try:
            e, h, light = measurements(row)
        except (ValueError, TypeError) as error:
            raise ValueError(f"{path}:{line}: invalid VCA measurement") from error
        energy += e
        temporal += h
        luminance += light
        count += 1
    if not count:
        raise ValueError(f"{path}: no frames")
    return energy / count, temporal / count, luminance / count
