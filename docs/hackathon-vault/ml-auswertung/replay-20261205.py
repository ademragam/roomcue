#!/usr/bin/env python3
"""Reproduce the offline SilentGuard model comparison from 2026-12-05."""

import argparse
from bisect import bisect_left
import csv
from math import ceil, hypot, log2
from pathlib import Path
from random import Random
from statistics import mean, pstdev
import sys


RECORDINGS = {
    "train-walk": "213536",
    "train-sit": "220106",
    "train-stand": "220156",
    "test-walk": "215628",
    "test-sit": "214139",
    "test-bend": "214338",
    "test-pickup": "214608",
    "test-lie": "214829",
}
SCALE_FLOORS = (0.10, 0.05, 0.10, 0.25)
MAX_WEARABLE_GAP_S = 0.25


def covered_windows(eligible, wearable_path):
    with wearable_path.open(newline="") as stream:
        samples = list(csv.DictReader(stream))
    origin = float(samples[0]["t_monotonic_s"])
    times = [float(row["t_monotonic_s"]) - origin for row in samples
             if row["clipped"] == "0" and row["overrun"] == "0"]
    for start, features in eligible:
        stop = start + 2.0
        first = bisect_left(times, start - 1e-8)
        last = bisect_left(times, stop - 1e-8)
        anchors = [start, *times[first:last], stop]
        if max(right - left for left, right in zip(anchors, anchors[1:])) <= MAX_WEARABLE_GAP_S:
            yield start, features


def unsplit_path_length(count):
    if count <= 1:
        return 0
    return 2 * sum(1 / i for i in range(1, count)) - 2 * (count - 1) / count


def isolation_tree(points, remaining_depth, rng):
    ranges = [(min(column), max(column)) for column in zip(*points)]
    varying = [i for i, (low, high) in enumerate(ranges) if low < high]
    if not remaining_depth or not varying:
        return unsplit_path_length(len(points))
    feature = rng.choice(varying)
    low, high = ranges[feature]
    split = low + (high - low) * rng.random()
    left = [point for point in points if point[feature] <= split]
    right = [point for point in points if point[feature] > split]
    return (feature, split, isolation_tree(left, remaining_depth - 1, rng),
            isolation_tree(right, remaining_depth - 1, rng))


def path_length(tree, point):
    if isinstance(tree, (float, int)):
        return tree
    feature, split, left, right = tree
    return 1 + path_length(left if point[feature] <= split else right, point)


def replay(writer, variant, recordings, training_labels):
    training = [point for label in training_labels for _, point in recordings[label]]
    columns = list(zip(*training))
    centers = [mean(column) for column in columns]
    scales = [max(pstdev(column), floor) for column, floor in zip(columns, SCALE_FLOORS)]
    rng = Random(0)
    count = len(training)
    trees = [isolation_tree(rng.sample(training, count), ceil(log2(count)), rng)
             for _ in range(256)]
    normalization = unsplit_path_length(count)
    for label, rows in recordings.items():
        if not label.startswith("test-"):
            continue
        for start, point in rows:
            z_score = hypot(*((value - center) / scale
                              for value, center, scale in zip(point, centers, scales)))
            depth = mean(path_length(tree, point) for tree in trees)
            forest_score = 2 ** (-depth / normalization)
            writer.writerow((variant, label, f"{start:.4f}",
                             *(f"{value:.6f}" for value in point),
                             f"{z_score:.6f}", f"{forest_score:.6f}"))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--data", type=Path, default=Path.home() / "lidar-probe")
    parser.add_argument("--pi-dir", type=Path, required=True,
                        help="Directory containing anomaly_replay.py from commit 3e14ab3")
    args = parser.parse_args()
    sys.path.insert(0, str(args.pi_dir.resolve()))
    from anomaly_replay import windows

    initial = {}
    screened = {}
    for label, timestamp in RECORDINGS.items():
        stem = args.data / f"{label}-20261205-{timestamp}"
        lidar = stem.with_name(stem.name + "-lidar.jsonl")
        wearable = stem.with_name(stem.name + "-wearable.csv")
        initial[label] = windows(lidar, wearable, False)
        screened[label] = list(covered_windows(initial[label], wearable))
    writer = csv.writer(sys.stdout, lineterminator="\n")
    writer.writerow(("variant", "recording", "window_start_s", "peak_g", "variation_g",
                     "cluster_extent_m", "cluster_still_s", "z_score", "isolation_forest_score"))
    replay(writer, "walk-initial", initial, ("train-walk",))
    replay(writer, "walk-screened", screened, ("train-walk",))
    replay(writer, "walk-sit-stand-screened", screened, ("train-walk", "train-sit", "train-stand"))


if __name__ == "__main__":
    main()
