#!/usr/bin/env python3
"""Evaluate marked SilentGuard recordings offline, grouped by participant and round."""

from bisect import bisect_left
from collections import Counter
import csv
from dataclasses import dataclass
import heapq
import json
from pathlib import Path
import re
import subprocess
import sys
import tempfile

import numpy as np


CORE = ("liegen_ruecken", "aufheben", "boden_sitzen", "liegen_seite", "sitzen")
EXTRAS = ("buecken", "gehen", "stehen")
POSITIVE = {"liegen_ruecken", "liegen_seite"}
METHODS = ("live_rule", "lidar_hint", "z_score", "logistic", "logistic_lidar", "logistic_wearable")
VAULT = Path(__file__).resolve().parents[1]
REPO = VAULT / "thermalguard" if (VAULT / "thermalguard").is_dir() else VAULT.parents[1]
FUSION_REV = "e31024a"


@dataclass
class Run:
    stem: str
    action: str
    person: str
    group: int
    markers: dict
    windows: list
    rule: list
    hint: list


def accepted_runs(data):
    with (data / "protokoll.csv").open(newline="") as stream:
        verdicts = {row["lauf"]: row["urteil"] for row in csv.DictReader(stream)}
    groups = Counter()
    for stem, verdict in sorted(verdicts.items(), key=lambda row: row[0][-15:]):
        match = re.fullmatch(r"m-([a-z_]+)-(berkan|adem)-\d{8}-\d{6}", stem)
        if not match or verdict not in {"OK", "OK mit Hinweis"}:
            continue
        action, person = match.groups()
        if action not in CORE + EXTRAS:
            continue
        groups[person, action] += 1
        yield stem, action, person, groups[person, action]
    expected = {(person, action): 3 if person == "berkan" else 1
                for person in ("berkan", "adem") for action in CORE}
    expected.update({("berkan", action): 1 for action in EXTRAS})
    if groups != expected:
        raise ValueError(f"Unexpected accepted recording counts: {groups}")


def features(wear, scans):
    axes = np.array([axes for _, axes in wear]) / 9.80665
    magnitude = np.linalg.norm(axes, axis=1)
    direction = axes.mean(axis=0)
    direction /= max(np.linalg.norm(direction), 1e-12)
    extents = [row["cluster_extent_m"] for _, row in scans if row["cluster_extent_m"] is not None]
    still = [row["cluster_still_s"] for _, row in scans if row["cluster_still_s"] is not None]
    z = [magnitude.max(), magnitude.std(), max(extents, default=0), max(still, default=0)]
    logistic = [*z[:2], *direction, np.median(extents) if extents else np.nan,
                max(still, default=np.nan), float(not extents)]
    return np.array(z), np.array(logistic)


def label_window(action, markers, start, end):
    if action not in POSITIVE:
        return 0
    if markers["E"] <= start and end <= markers["A"]:
        return 1
    if end <= markers["B"] or start >= markers["A"] + 3:
        return 0
    return None


def build_windows(wear, scans, action, markers):
    wt = [t for t, _ in wear]
    lt = [t for t, _ in scans]
    start, end = max(wt[0], lt[0]), min(wt[-1], lt[-1])
    windows = []
    for index in range(int(end - start - 2) + 1):
        a, b = start + index, start + index + 2
        w0, w1 = bisect_left(wt, a), bisect_left(wt, b)
        l0, l1 = bisect_left(lt, a), bisect_left(lt, b)
        if w1 - w0 < 20 or l1 - l0 < 5:
            continue
        if wt[w1 - 1] - wt[w0] < 1.5 or lt[l1 - 1] - lt[l0] < 1.5:
            continue
        times = [a, *wt[w0:w1], b]
        if max(y - x for x, y in zip(times, times[1:])) > 0.25:
            continue
        z, logistic = features(wear[w0:w1], scans[l0:l1])
        windows.append((index, b, label_window(action, markers, a, b), z, logistic))
    return windows


def replay(inputs, rows, scans):
    live = inputs()
    rule, hint = [], []
    previous_hint = False
    streams = ([(float(row["t_monotonic_s"]), 0, row) for row in rows],
               [(t, 1, row) for t, row in scans])
    fields = ("t_ms", "ax_m_s2", "ay_m_s2", "az_m_s2", "clipped", "overrun")
    for timestamp, stream, row in heapq.merge(*streams, key=lambda event: event[:2]):
        if stream == 0:
            live.wearable(",".join(row[field] for field in fields).encode("ascii"),
                          ("recorded-nano", 5005), timestamp)
        else:
            alarm = live.lidar(json.dumps(row), timestamp)
            if alarm:
                rule.append(timestamp)
            current = row["lidar_hint"]
            if current and not previous_hint:
                hint.append(timestamp)
            previous_hint = current
    return rule, hint


def read_run(data, inputs, stem, action, person, group):
    with (data / f"{stem}-wearable.csv").open(newline="") as stream:
        rows = list(csv.DictReader(stream))
    with (data / f"{stem}-markers.csv").open(newline="") as stream:
        markers = {row["marker"]: float(row["t_monotonic_s"]) for row in csv.DictReader(stream)}
    if action != "gehen" and (set(markers) != {"B", "E", "A"}
                              or not markers["B"] < markers["E"] < markers["A"]):
        raise ValueError(f"Missing or invalid markers: {stem}")
    with (data / f"{stem}-lidar.jsonl").open() as stream:
        scans = [(row["t_monotonic_s"], row) for row in map(json.loads, stream) if row]
    wear = [(float(row["t_monotonic_s"]), axes) for row in rows
            if row["clipped"] == row["overrun"] == "0"
            and np.isfinite(axes := tuple(float(row[f"a{axis}_m_s2"]) for axis in "xyz")).all()]
    for times in ([float(row["t_monotonic_s"]) for row in rows], [t for t, _ in scans]):
        if not times or not np.isfinite(times).all() or times != sorted(times):
            raise ValueError(f"Missing or unordered timestamps: {stem}")
    windows = build_windows(wear, scans, action, markers)
    if not windows:
        raise ValueError(f"No valid windows: {stem}")
    rule, hint = replay(inputs, rows, scans)
    return Run(stem, action, person, group, markers, windows, rule, hint)


def fit_logistic_parameters(x, y, columns):
    x = x[:, columns]
    fill = np.nanmedian(x, axis=0)
    x = np.where(np.isnan(x), fill, x)
    center, scale = x.mean(axis=0), x.std(axis=0)
    scale[scale < 1e-12] = 1
    x = np.column_stack((np.ones(len(x)), (x - center) / scale))
    counts = np.bincount(y)
    weights = len(y) / (2 * counts[y])
    penalty = np.diag([0, *([1] * (x.shape[1] - 1))])
    beta = np.zeros(x.shape[1])
    for _ in range(50):
        prob = 1 / (1 + np.exp(-np.clip(x @ beta, -40, 40)))
        gradient = x.T @ ((prob - y) * weights) + penalty @ beta
        curvature = prob * (1 - prob) * weights
        step = np.linalg.solve((x.T * curvature) @ x + penalty, gradient)
        beta -= step
        if np.linalg.norm(step) < 1e-8:
            break

    return fill, center, scale, beta


def fit_logistic(x, y, columns):
    fill, center, scale, beta = fit_logistic_parameters(x, y, columns)

    def predict(values):
        values = values[:, columns]
        values = np.where(np.isnan(values), fill, values)
        logit = beta[0] + ((values - center) / scale) @ beta[1:]
        return 1 / (1 + np.exp(-np.clip(logit, -40, 40)))

    return predict


def fit(train):
    negatives = np.array([w[3] for run in train if run.action not in POSITIVE for w in run.windows])
    center = negatives.mean(axis=0)
    scale = np.maximum(negatives.std(axis=0), [0.10, 0.05, 0.10, 0.25])

    def z_score(values):
        return np.linalg.norm((values - center) / scale, axis=1)

    labeled = [w for run in train for w in run.windows if w[2] is not None]
    x = np.array([w[4] for w in labeled])
    y = np.array([w[2] for w in labeled])
    models = {
        "logistic": fit_logistic(x, y, list(range(8))),
        "logistic_lidar": fit_logistic(x, y, [5, 6, 7]),
        "logistic_wearable": fit_logistic(x, y, [0, 1, 2, 3, 4]),
    }
    return z_score, float(np.percentile(z_score(negatives), 99)), models


def sustained(windows, flags):
    count, previous, events = 0, None, []
    for (index, end, *_), flag in zip(windows, flags):
        count = (count + 1 if previous == index - 1 else 1) if flag else 0
        if count == 3:
            events.append(end)
        previous = index
    return events


def evaluate(writer, run, models, split):
    z_score, threshold, logistic = models
    z = z_score(np.array([w[3] for w in run.windows]))
    values = np.array([w[4] for w in run.windows])
    events = {"live_rule": run.rule, "lidar_hint": run.hint,
              "z_score": sustained(run.windows, z > threshold)}
    events.update({method: sustained(run.windows, predict(values) >= 0.5)
                   for method, predict in logistic.items()})
    for method in METHODS:
        times = events[method]
        delay, in_phase = "", ""
        if run.action in POSITIVE:
            e, a = run.markers["E"], run.markers["A"]
            delay = f"{times[0] - e:.3f}" if times else ""
            in_phase = int(any(e <= t <= a for t in times))
        writer.writerow((split, run.stem, run.action, method, int(bool(times)),
                         in_phase, delay, len(run.windows)))


def main():
    data = Path(sys.argv[1]).expanduser() if len(sys.argv) > 1 else Path.home() / "lidar-probe"
    manifest = list(accepted_runs(data))
    with tempfile.TemporaryDirectory() as source:
        for name in ("live_fusion", "fusion", "record_wearable", "dashboard"):
            contents = subprocess.check_output(
                ["git", "-C", str(REPO), "show", f"{FUSION_REV}:pi/{name}.py"])
            (Path(source) / f"{name}.py").write_bytes(contents)
        sys.path.insert(0, source)
        from live_fusion import LiveInputs

        runs = [read_run(data, LiveInputs, *record) for record in manifest]
    berkan = [run for run in runs if run.person == "berkan" and run.action in CORE]
    adem = [run for run in runs if run.person == "adem"]
    extras = [run for run in runs if run.action in EXTRAS]
    writer = csv.writer(sys.stdout, lineterminator="\n")
    writer.writerow(("split", "recording", "action", "method", "alarm_in_run",
                     "alarm_starts_in_lie_phase", "first_alarm_relative_to_E_s", "windows"))
    for round_number in (1, 2, 3):
        model = fit([run for run in berkan if run.group != round_number])
        for run in berkan:
            if run.group == round_number:
                evaluate(writer, run, model, f"berkan_r{round_number}")
    model = fit(berkan)
    for run in adem:
        evaluate(writer, run, model, "adem_holdout")
    for run in extras:
        evaluate(writer, run, model, "berkan_extras")


if __name__ == "__main__":
    main()
