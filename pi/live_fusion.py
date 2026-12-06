#!/usr/bin/env python3
"""Run the LiDAR and WLAN wearable fusion on the Pi."""

import argparse
from contextlib import nullcontext
import json
import os
from pathlib import Path
import selectors
import signal
import socket
import subprocess
import sys
import time
from uuid import uuid4

from dashboard import serve_dashboard

from fusion import AccelerationTrigger, Fusion
from gpio_alarm import gpio_alarm
from ml_score import MlModel, MlScorer
from record_wearable import MAX_LINE_BYTES, MILLIS_PERIOD, parse_sample


ENVIRONMENTAL = Path(__file__).resolve().parents[1] / "environmental"


class LiveInputs:
    def __init__(self, scorer=None):
        self.fusion = Fusion()
        self.trigger = AccelerationTrigger()
        self.sender = None
        self.previous_nano_ms = None
        self.scorer = scorer

    def wearable(self, packet, sender, now):
        try:
            if len(packet) > MAX_LINE_BYTES:
                raise ValueError("wearable packet too long")
            nano_ms, fields = parse_sample(packet.rstrip(b"\r\n"))
        except ValueError:
            self.trigger.reset()
            self.fusion.invalidate("wearable")
            return

        nano_restarted = (self.previous_nano_ms is not None
                          and 0 < self.previous_nano_ms - nano_ms <= MILLIS_PERIOD // 2)
        if sender != self.sender or nano_restarted:
            self.fusion.invalidate("wearable")
        self.sender = sender
        self.previous_nano_ms = nano_ms

        if fields[4:] != ["0", "0"]:
            self.trigger.reset()
            self.fusion.invalidate("wearable")
            return
        if self.scorer is not None:
            self.scorer.wearable(now, tuple(map(float, fields[1:4])))
        if not self.fusion.fresh(self.fusion.last_wearable, now):
            self.trigger.reset()
        if self.fusion.wearable(now, now):
            event = self.trigger.sample(now, nano_ms, tuple(map(float, fields[1:4])))
            if event is not None:
                self.fusion.motion_event(event, now)

    def lidar(self, line, now):
        try:
            status = json.loads(line)
            timestamp = status["t_monotonic_s"]
            if type(timestamp) not in (int, float) or not self.fusion.fresh(timestamp, now):
                raise ValueError("invalid LiDAR timestamp")
            alarm = self.fusion.lidar(timestamp, status["cluster_present"],
                                      status["lidar_hint"], now)
            if self.scorer is not None:
                self.scorer.lidar(status)
            return alarm
        except (ValueError, KeyError, TypeError, OverflowError):
            self.fusion.invalidate("lidar")
            return None


def report_ml(scorer, now):
    """Print 'person on the floor' detections to stderr; only long-lie events raise an alarm."""
    for window_end, probability in scorer.tick(now):
        print(json.dumps({"ml_status": "Person am Boden (KI)", "model": scorer.model.name,
                          "window_end_t_monotonic_s": window_end,
                          "probability": round(probability, 3)}), file=sys.stderr, flush=True)
    if scorer.geometry_fields is False:
        return "LiDAR JSON lacks cluster_extent_m/cluster_still_s; ML score disabled"
    return None


def long_lie_alarm(window_end, floor_since):
    return {"status": "Person liegt am Boden", "source": "on-device AI",
            "t_monotonic_s": window_end, "on_floor_since_t_monotonic_s": floor_since,
            "seconds_on_floor": round(window_end - floor_since, 1)}


def forward_streams(sock, lidar, dashboard=None, beep=None, scorer=None):
    inputs = LiveInputs(scorer)
    # With the long-lie alarm on, only a person still on the floor sounds the
    # speaker; the faster rule alarm then shows on the dashboard only.
    long_lie_on = scorer is not None and scorer.alarm_after is not None
    rule_beep = None if long_lie_on else beep
    warned = False
    partial = b""
    alarm_id = None
    with selectors.DefaultSelector() as selector:
        selector.register(sock, selectors.EVENT_READ, "wearable")
        selector.register(lidar.stdout, selectors.EVENT_READ, "lidar")
        while True:
            for key, _ in selector.select(timeout=0.1):
                if key.data == "wearable":
                    packet, sender = sock.recvfrom(MAX_LINE_BYTES + 1)
                    inputs.wearable(packet, sender, time.monotonic())
                    continue

                chunk = os.read(key.fd, 4096)
                if not chunk:
                    returncode = lidar.wait(timeout=2)
                    raise OSError(f"LiDAR process ended (exit {returncode})")
                lines = (partial + chunk).split(b"\n")
                partial = lines.pop()
                for line in lines:
                    alarm = inputs.lidar(line, time.monotonic())
                    if alarm is not None:
                        print(json.dumps(alarm), flush=True)
                        alarm_id = uuid4().hex
                        if rule_beep is not None:
                            rule_beep()
            now = time.monotonic()
            if scorer is not None:
                warning = report_ml(scorer, now)
                if warning and not warned:
                    print(warning, file=sys.stderr, flush=True)
                    warned = True
                for window_end, floor_since in scorer.take_long_lie():
                    print(json.dumps(long_lie_alarm(window_end, floor_since)), flush=True)
                    alarm_id = uuid4().hex
                    if beep is not None:
                        beep()
            if dashboard is not None:
                dashboard.publish(inputs.fusion, now, alarm_id,
                                  scorer.snapshot(now) if scorer is not None else None)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--udp-port", type=int, default=5005)
    parser.add_argument("--lidar-dir", type=Path, default=ENVIRONMENTAL)
    parser.add_argument("--area-file", type=Path)
    parser.add_argument("--long-extent", type=float, default=0.60, metavar="METRES")
    parser.add_argument("--dashboard-port", type=int, help="serve the local dashboard on this port")
    audio = parser.add_mutually_exclusive_group()
    audio.add_argument("--alarm-audio-dir", type=Path, help="directory with MP3 alarm announcements")
    audio.add_argument("--gpio-alarm", action="store_true", help="beep for about 5 s on Pi 5 GPIO 18")
    parser.add_argument("--ml-model", type=Path,
                        help="optional JSON model; shows whether a person lies on the floor (shadow mode)")
    parser.add_argument("--ml-threshold", type=float, metavar="P",
                        help="with --ml-model: score threshold instead of the model's 0.5")
    parser.add_argument("--ml-alarm-after", type=float, metavar="SECONDS",
                        help="with --ml-model: raise the alarm when the person stays on the floor this long")
    args = parser.parse_args()
    if args.ml_threshold is not None and (args.ml_model is None or not 0 < args.ml_threshold < 1):
        parser.error("--ml-threshold needs --ml-model and a value between 0 and 1")
    if args.ml_alarm_after is not None:
        if args.ml_model is None:
            parser.error("--ml-alarm-after requires --ml-model")
        if not 0 < args.ml_alarm_after < float("inf"):
            parser.error("--ml-alarm-after must be a positive number of seconds")
    scorer = None
    if args.ml_model is not None:
        try:
            model = MlModel.load(args.ml_model)
            if args.ml_threshold is not None:
                model.threshold = args.ml_threshold
            scorer = MlScorer(model, alarm_after=args.ml_alarm_after)
        except (OSError, ValueError, KeyError, TypeError) as error:
            parser.error(f"--ml-model: {error}")
    if args.dashboard_port is not None and not 1 <= args.dashboard_port <= 65535:
        parser.error("--dashboard-port must be between 1 and 65535")
    if args.alarm_audio_dir is not None:
        if args.dashboard_port is None:
            parser.error("--alarm-audio-dir requires --dashboard-port")
        if not any(args.alarm_audio_dir.glob("*.mp3")):
            parser.error("--alarm-audio-dir must contain at least one MP3")
    if not 1 <= args.udp_port <= 65535:
        parser.error("--udp-port must be between 1 and 65535")
    lidar_dir = args.lidar_dir.resolve()
    area_file = (args.area_file or lidar_dir / "lidar/area.json").resolve()
    if not area_file.is_file():
        parser.error(f"saved LiDAR area not found: {area_file}")

    command = [sys.executable, "-u", "lidar/lidar_test.py", "live", "--no-plot",
               "--area-file", str(area_file), "--long-extent", str(args.long_extent), "--json"]
    dashboard_server = (serve_dashboard(args.dashboard_port, args.alarm_audio_dir) if args.dashboard_port
                        else nullcontext())
    alarm_output = gpio_alarm() if args.gpio_alarm else nullcontext()
    try:
        with (dashboard_server as dashboard, alarm_output as beep,
              socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as sock):
            if dashboard is not None:
                print(f"Dashboard at http://127.0.0.1:{args.dashboard_port}", file=sys.stderr)
            sock.bind(("0.0.0.0", args.udp_port))
            with subprocess.Popen(command, cwd=lidar_dir, stdout=subprocess.PIPE,
                                  start_new_session=True) as lidar:
                print(f"LiDAR starting. Listening for wearable on UDP {args.udp_port}.",
                      file=sys.stderr, flush=True)
                try:
                    forward_streams(sock, lidar, dashboard, beep, scorer)
                finally:
                    if lidar.poll() is None:
                        lidar.send_signal(signal.SIGINT)
                        try:
                            lidar.wait(timeout=3)
                        except subprocess.TimeoutExpired:
                            lidar.kill()
                            lidar.wait()
    except KeyboardInterrupt:
        return 0
    except (ImportError, OSError, subprocess.TimeoutExpired) as error:
        parser.exit(1, f"{error}\n")


if __name__ == "__main__":
    sys.exit(main())
