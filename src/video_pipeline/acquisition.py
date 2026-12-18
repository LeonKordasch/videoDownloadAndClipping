"""Read local frame tables exported by VCA."""

import csv
from pathlib import Path


def frames(path: Path):
    with path.open(encoding="utf-8-sig", newline="") as stream:
        reader = csv.DictReader(stream, skipinitialspace=True)
        names = reader.fieldnames or []
        if any(names.count(key) != 1 for key in ("E", "h", "L")):
            raise ValueError(f"{path}: expected unique E, h and L columns")
        for row in reader:
            yield reader.line_num, row
