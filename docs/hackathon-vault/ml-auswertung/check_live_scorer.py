#!/usr/bin/env python3
"""Replay recorded runs through the live path (LiveInputs + MlScorer) and compare with offline scores.

    python3 -B ml-auswertung/check_live_scorer.py "$HOME/lidar-probe" ~/thermalguard-ml-score/pi \
        ~/thermalguard-ml-score/pi/models/silentguard-logreg-20261206.json
"""

import csv
import heapq
import json
from pathlib import Path
import sys
import time

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
import eval_supervised as ev  # noqa: E402


def offline_probability(spec, x):
    x = np.where(np.isnan(x), spec["fill"], x)
    logit = spec["intercept"] + ((x - spec["center"]) / spec["scale"]) @ np.array(spec["coef"])
    return 1 / (1 + np.exp(-np.clip(logit, -40, 40)))


def replay_live(live_fusion, ml_score, model, stem, data):
    scorer = ml_score.MlScorer(model, keep_history=True)
    inputs = live_fusion.LiveInputs(scorer)
    with (data / f"{stem}-wearable.csv").open(newline="") as f:
        rows = list(csv.DictReader(f))
    with (data / f"{stem}-lidar.jsonl").open() as f:
        lines = [line for line in f if line.strip()]
    fields = ("t_ms", "ax_m_s2", "ay_m_s2", "az_m_s2", "clipped", "overrun")
    events = heapq.merge(((float(r["t_monotonic_s"]), 0, r) for r in rows),
                         ((json.loads(l)["t_monotonic_s"], 1, l) for l in lines), key=lambda e: e[:2])
    rule_alarms, last = [], None
    tick_seconds = []
    for t, stream, payload in events:
        if stream == 0:
            inputs.wearable(",".join(payload[k] for k in fields).encode(), ("recorded-nano", 5005), t)
        else:
            alarm = inputs.lidar(payload, t)
            if alarm:
                rule_alarms.append(t)
        started = time.perf_counter()
        before = len(scorer.history)
        scorer.tick(t)
        if len(scorer.history) > before:
            tick_seconds.append((time.perf_counter() - started) / (len(scorer.history) - before))
        last = t
    scorer.tick(last + 10)
    return scorer, rule_alarms, tick_seconds


def main():
    data, pi_dir, model_path = (Path(a).expanduser() for a in sys.argv[1:4])
    sys.path.insert(0, str(pi_dir.resolve()))
    import live_fusion
    import ml_score
    spec = json.loads(model_path.read_text())
    model = ml_score.MlModel(spec)
    for key in ("fill", "center", "scale"):
        spec[key] = np.array(spec[key])

    manifest = list(ev.accepted_runs(data))
    worst, compared, extra_live, missing_live, event_mismatch, timings = 0.0, 0, 0, 0, [], []
    print("run,action,windows_offline,windows_live_matched,max_abs_diff,offline_events,live_events")
    for stem, action, person, group in manifest:
        run = ev.read_run(data, live_fusion.LiveInputs, stem, action, person, group)
        offline = {w[0]: (w[1], w[4]) for w in run.windows}
        x = np.array([w[4] for w in run.windows])
        p_off = dict(zip(offline, offline_probability(spec, x)))
        scorer, _, ticks = replay_live(live_fusion, ml_score, model, stem, data)
        timings += ticks
        live = {index: p for index, _, p in scorer.history if p is not None}
        matched = [i for i in offline if i in live]
        missing_live += len(offline) - len(matched)
        extra = [i for i in live if i not in offline]
        extra_live += len(extra)
        diff = max((abs(live[i] - p_off[i]) for i in matched), default=0.0)
        worst = max(worst, diff)
        compared += len(matched)
        off_events = ev.sustained(run.windows, [p_off[w[0]] >= 0.5 for w in run.windows])
        live_events = [t for t, _ in scorer.events]
        # live may add events only from extra tail windows; compare the ones inside the offline range
        last_end = max(w[1] for w in run.windows)
        live_in_range = [t for t in live_events if t <= last_end + 1e-9]
        if len(off_events) != len(live_in_range) or any(abs(a - b) > 1e-6 for a, b in zip(off_events, live_in_range)):
            event_mismatch.append(stem)
        print(f"{stem},{action},{len(offline)},{len(matched)},{diff:.2e},{len(off_events)},{len(live_in_range)}")
    print(f"\nWindows compared: {compared}; offline windows missing live: {missing_live}; "
          f"extra live windows (run tails): {extra_live}")
    print(f"Max |p_live - p_offline|: {worst:.2e}; runs with event mismatch: {event_mismatch or 'none'}")
    t = np.array(timings) * 1e3
    print(f"Scoring time per window on this machine: median {np.median(t):.3f} ms, max {t.max():.3f} ms "
          f"({len(t)} windows)")


if __name__ == "__main__":
    main()
