#!/usr/bin/env python3
"""Run the LiDAR and WLAN wearable fusion on the Pi."""

import argparse
import json
import os
from pathlib import Path
import selectors
import signal
import socket
import subprocess
import sys
import time

from fusion import AccelerationTrigger, Fusion
from record_wearable import MAX_LINE_BYTES, MILLIS_PERIOD, parse_sample


ENVIRONMENTAL = Path(__file__).resolve().parents[1] / "environmental"


class LiveInputs:
    def __init__(self):
        self.fusion = Fusion()
        self.trigger = AccelerationTrigger()
        self.sender = None
        self.previous_nano_ms = None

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
            if type(timestamp) not in (int, float):
                raise ValueError("invalid LiDAR timestamp")
            return self.fusion.lidar(timestamp, status["cluster_present"],
                                     status["lidar_hint"], now)
        except (ValueError, KeyError, TypeError, OverflowError):
            self.fusion.invalidate("lidar")
            return None


def forward_streams(sock, lidar):
    inputs = LiveInputs()
    partial = b""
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


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--udp-port", type=int, default=5005)
    parser.add_argument("--lidar-dir", type=Path, default=ENVIRONMENTAL)
    parser.add_argument("--area-file", type=Path)
    parser.add_argument("--long-extent", type=float, default=0.60, metavar="METRES")
    args = parser.parse_args()
    if not 1 <= args.udp_port <= 65535:
        parser.error("--udp-port must be between 1 and 65535")
    lidar_dir = args.lidar_dir.resolve()
    area_file = (args.area_file or lidar_dir / "lidar/area.json").resolve()
    if not area_file.is_file():
        parser.error(f"saved LiDAR area not found: {area_file}")

    command = [sys.executable, "-u", "lidar/lidar_test.py", "live", "--no-plot",
               "--area-file", str(area_file), "--long-extent", str(args.long_extent), "--json"]
    try:
        with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as sock:
            sock.bind(("0.0.0.0", args.udp_port))
            with subprocess.Popen(command, cwd=lidar_dir, stdout=subprocess.PIPE,
                                  start_new_session=True) as lidar:
                print(f"LiDAR starting. Listening for wearable on UDP {args.udp_port}.",
                      file=sys.stderr, flush=True)
                try:
                    forward_streams(sock, lidar)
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
    except (OSError, subprocess.TimeoutExpired) as error:
        parser.exit(1, f"{error}\n")


if __name__ == "__main__":
    sys.exit(main())
