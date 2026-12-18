import argparse
import sys
from pathlib import Path

from .processing import summarize


def main():
    parser = argparse.ArgumentParser(description="Summarize VCA frame CSVs, one per video.")
    parser.add_argument("tables", type=Path, nargs="+")
    args = parser.parse_args()
    try:
        summarize(args.tables, sys.stdout)
    except (OSError, ValueError) as error:
        parser.error(str(error))


if __name__ == "__main__":
    main()
