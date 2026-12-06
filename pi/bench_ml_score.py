#!/usr/bin/env python3
"""Measure ML scoring time per 2-second window on this machine (standard library only).

    python3 -B pi/bench_ml_score.py pi/models/silentguard-logreg-20261206.json

Feeds ten minutes of synthetic 50 Hz wearable and 10 Hz LiDAR data and times
each closed window, i.e. feature extraction plus the logistic regression.
"""

import math
import statistics
import sys
import time

from fusion import GRAVITY
from ml_score import MlModel, MlScorer


def main():
    scorer = MlScorer(MlModel.load(sys.argv[1]))
    durations = []
    for step in range(600 * 50):
        t = 1000 + step / 50
        wobble = 0.3 * math.sin(step / 7)
        scorer.wearable(t, (wobble, 0.1, GRAVITY + wobble))
        if step % 5 == 0:
            scorer.lidar({"t_monotonic_s": t, "cluster_present": True, "lidar_hint": False,
                          "cluster_extent_m": 0.4 + 0.1 * math.sin(step / 300), "cluster_still_s": 2.0})
        before = scorer.next_index
        started = time.perf_counter()
        scorer.tick(t)
        closed = scorer.next_index - before
        if closed:
            durations.append((time.perf_counter() - started) / closed)
    ms = sorted(d * 1000 for d in durations)
    print(f"{len(ms)} windows: median {statistics.median(ms):.3f} ms, "
          f"95th percentile {ms[int(0.95 * len(ms))]:.3f} ms, max {ms[-1]:.3f} ms per window")


if __name__ == "__main__":
    main()
