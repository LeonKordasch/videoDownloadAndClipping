"""Produce tables compatible with the internship comparison notebook."""

import csv

from .analysis import averages


def summarize(paths, output):
    results = {}
    for path in paths:
        video = path.stem.removesuffix("_frame_data")
        if not video or video in results:
            raise ValueError(f"{path}: empty or duplicate video ID")
        results[video] = averages(path)
    writer = csv.writer(output, delimiter=";", lineterminator="\n")
    writer.writerow(["video", "avg_E", "avg_h", "avg_L"])
    for video, values in results.items():
        writer.writerow([video, *(f"{v:.6f}".replace(".", ",") for v in values)])
