#!/usr/bin/env python3
"""Replay a recorded LiDAR + wearable run through the live fusion and dashboard.

Demo fallback when hardware fails: the recorded data passes through the same
LiveInputs, Fusion and optional MlScorer as live, paced in real time. The
dashboard labels itself as a replay.

    python3 -B pi/replay_dashboard.py ~/lidar-probe/m-liegen_seite-berkan-20261205-235417 \
        --dashboard-port 8080 --ml-model pi/models/silentguard-logreg-20261206.json --loop
"""

import argparse
import csv
import heapq
import json
from pathlib import Path
import sys
import time
from uuid import uuid4

from dashboard import serve_dashboard
from live_fusion import LiveInputs
from ml_score import MlModel, MlScorer

FIELDS = ("t_ms", "ax_m_s2", "ay_m_s2", "az_m_s2", "clipped", "overrun")


def load_events(stem):
    with Path(f"{stem}-wearable.csv").open(newline="") as stream:
        rows = list(csv.DictReader(stream))
    with Path(f"{stem}-lidar.jsonl").open() as stream:
        lines = [line for line in stream if line.strip()]
    wearable = [(float(row["t_monotonic_s"]), 0, ",".join(row[k] for k in FIELDS).encode()) for row in rows]
    lidar = [(json.loads(line)["t_monotonic_s"], 1, line) for line in lines]
    return list(heapq.merge(wearable, lidar, key=lambda event: event[:2]))


def replay_once(events, dashboard, model, speed):
    scorer = MlScorer(model) if model else None
    inputs = LiveInputs(scorer)
    alarm_id = None
    first = events[0][0]
    wall_start = time.monotonic()
    for t, stream, payload in events:
        delay = wall_start + (t - first) / speed - time.monotonic()
        if delay > 0:
            time.sleep(delay)
        if stream == 0:
            inputs.wearable(payload, ("recorded-nano", 5005), t)
        else:
            alarm = inputs.lidar(payload, t)
            if alarm is not None:
                print(json.dumps({**alarm, "replay": True}), flush=True)
                alarm_id = uuid4().hex
        if scorer is not None:
            for end, probability in scorer.tick(t):
                print(json.dumps({"ml_status": "ML-Verdacht (Schattenmodus)", "replay": True,
                                  "window_end_t_monotonic_s": end, "probability": round(probability, 3)}),
                      file=sys.stderr, flush=True)
        if dashboard is not None:
            dashboard.publish(inputs.fusion, t, alarm_id, scorer.snapshot(t) if scorer else None)
    return alarm_id


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("stem", type=Path, help="recording path without -lidar.jsonl / -wearable.csv")
    parser.add_argument("--dashboard-port", type=int, default=8080)
    parser.add_argument("--alarm-audio-dir", type=Path)
    parser.add_argument("--ml-model", type=Path)
    parser.add_argument("--speed", type=float, default=1.0, help="replay speed factor (1 = real time)")
    parser.add_argument("--loop", action="store_true", help="repeat until Ctrl+C")
    args = parser.parse_args()
    if not args.speed > 0:
        parser.error("--speed must be positive")
    try:
        events = load_events(args.stem)
        model = MlModel.load(args.ml_model) if args.ml_model else None
    except (OSError, ValueError, KeyError, TypeError) as error:
        parser.error(str(error))
    if not events:
        parser.error("recording is empty")
    with serve_dashboard(args.dashboard_port, args.alarm_audio_dir) as dashboard:
        dashboard.replay = args.stem.name
        print(f"Replay dashboard at http://127.0.0.1:{args.dashboard_port} ({args.stem.name})",
              file=sys.stderr, flush=True)
        try:
            while True:
                replay_once(events, dashboard, model, args.speed)
                if not args.loop:
                    time.sleep(5)  # keep the final state visible briefly
                    break
                time.sleep(3)
        except KeyboardInterrupt:
            pass
    return 0


if __name__ == "__main__":
    sys.exit(main())
