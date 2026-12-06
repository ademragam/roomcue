#!/usr/bin/env python3
"""Fit a normal-motion reference and score paired LiDAR and wearable recordings."""

import argparse
from bisect import bisect_left
import csv
import json
import math
from pathlib import Path
import statistics
import sys

from fusion import GRAVITY


WEARABLE_FEATURES = ("peak_g", "variation_g")
LIDAR_FEATURES = ("cluster_extent_m", "cluster_still_s")
WINDOW_SECONDS = 2
STRIDE_SECONDS = 1


def windows(lidar_path, wearable_path, legacy_presence):
    with lidar_path.open() as stream:
        scans = [json.loads(line) for line in stream if line.strip()]
    with wearable_path.open(newline="") as stream:
        rows = list(csv.DictReader(stream))
    if not rows or not scans:
        raise ValueError(f"{lidar_path.name}: empty sensor stream")

    if not legacy_presence and any(
        field not in scan for scan in scans for field in LIDAR_FEATURES
    ):
        raise ValueError(f"{lidar_path.name}: missing LiDAR geometry fields. "
                         "Use --legacy-presence for old recordings or capture new data.")

    reference = float(rows[0]["t_monotonic_s"])
    imu = []
    for row in rows:
        if row["clipped"] == "0" and row["overrun"] == "0":
            axes = [float(row[key]) for key in ("ax_m_s2", "ay_m_s2", "az_m_s2")]
            if all(map(math.isfinite, axes)):
                imu.append((float(row["t_monotonic_s"]), math.hypot(*axes) / GRAVITY))
    lidar_times = [row["t_monotonic_s"] for row in scans]
    imu_times = [sample[0] for sample in imu]
    for times in (lidar_times, imu_times):
        if not times or not all(map(math.isfinite, times)) or times != sorted(times):
            raise ValueError(f"{lidar_path.name}: missing or unordered timestamps")

    start = max(lidar_times[0], imu_times[0])
    end = min(lidar_times[-1], imu_times[-1])
    result = []
    while start + WINDOW_SECONDS <= end:
        stop = start + WINDOW_SECONDS
        i, j = (bisect_left(imu_times, t) for t in (start, stop))
        k, l = (bisect_left(lidar_times, t) for t in (start, stop))
        if (j - i >= 20 and l - k >= 5
                and imu_times[j - 1] - imu_times[i] >= 1.5
                and lidar_times[l - 1] - lidar_times[k] >= 1.5):
            magnitudes = [sample[1] for sample in imu[i:j]]
            window_scans = scans[k:l]
            motion = (max(magnitudes), statistics.pstdev(magnitudes))
            if legacy_presence:
                spatial = (statistics.mean(scan["cluster_present"] for scan in window_scans),)
            else:
                spatial = tuple(
                    max((scan[field] for scan in window_scans if scan[field] is not None),
                        default=0.0)
                    for field in LIDAR_FEATURES
                )
            result.append((start - reference, motion + spatial))
        start += STRIDE_SECONDS
    if not result:
        raise ValueError(f"{lidar_path.name}: no overlapping windows with enough samples")
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for option in ("train", "score"):
        parser.add_argument(f"--{option}", nargs=2, action="append", required=True,
                            type=Path, metavar=("LIDAR_JSONL", "WEARABLE_CSV"))
    parser.add_argument("--legacy-presence", action="store_true",
                        help="replace LiDAR geometry with presence fraction for older recordings")
    parser.add_argument("--isolation-forest", action="store_true",
                        help="include an Isolation Forest score (requires scikit-learn)")
    args = parser.parse_args()
    lidar_features = ("presence_fraction",) if args.legacy_presence else LIDAR_FEATURES
    features = WEARABLE_FEATURES + lidar_features
    scale_floors = (0.10, 0.05, 0.10) if args.legacy_presence else (0.10, 0.05, 0.10, 0.25)

    forest = None
    if args.isolation_forest:
        try:
            from sklearn.ensemble import IsolationForest
        except ImportError:
            parser.exit(1, "Install scikit-learn to use --isolation-forest.\n")
        forest = IsolationForest(random_state=0)
    try:
        train_paths = {path.resolve() for pair in args.train for path in pair}
        if any(path.resolve() in train_paths for pair in args.score for path in pair):
            raise ValueError("use different recordings for training and scoring")

        training = [features for pair in args.train for _, features in windows(*pair, args.legacy_presence)]
        if len(training) < 2:
            raise ValueError("at least two normal-motion windows are required")
        columns = list(zip(*training))
        centers = [statistics.mean(column) for column in columns]
        scales = [max(statistics.pstdev(column), floor)
                  for column, floor in zip(columns, scale_floors)]

        if forest is not None:
            forest.fit(training)

        writer = csv.writer(sys.stdout)
        forest_header = ("isolation_forest_score",) if forest is not None else ()
        writer.writerow(("recording", "window_start_s", *features, "z_score", *forest_header))
        for pair in args.score:
            recording = windows(*pair, args.legacy_presence)
            forest_scores = None
            if forest is not None:
                forest_scores = -forest.score_samples([values for _, values in recording])
            for index, (start, values) in enumerate(recording):
                distance = math.hypot(*(
                    (value - center) / scale
                    for value, center, scale in zip(values, centers, scales)
                ))
                forest_fields = () if forest_scores is None else (f"{forest_scores[index]:.4f}",)
                writer.writerow((pair[0].stem, f"{start:.2f}", *(f"{value:.4f}" for value in values),
                                 f"{distance:.4f}", *forest_fields))
    except (OSError, ValueError, KeyError) as error:
        parser.exit(1, f"{error}\n")


if __name__ == "__main__":
    main()
