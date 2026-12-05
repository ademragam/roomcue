#!/usr/bin/env python3
"""Record the LIS2DH stream with timestamps from the receiving Pi."""

import argparse
import csv
import math
import sys
import time
from pathlib import Path


HEADER = b"t_ms,ax_m_s2,ay_m_s2,az_m_s2,clipped,overrun"
MILLIS_PERIOD = 1 << 32
MAX_LINE_BYTES = 256


def parse_sample(line):
    fields = line.decode("ascii").split(",")
    if len(fields) != 6 or not fields[0].isdigit():
        raise ValueError("expected six sample fields and an unsigned timestamp")
    t_ms = int(fields[0])
    if not 0 <= t_ms < MILLIS_PERIOD:
        raise ValueError("timestamp outside uint32 range")
    if not all(math.isfinite(float(axis)) for axis in fields[1:4]):
        raise ValueError("non-finite acceleration")
    if any(flag not in ("0", "1") for flag in fields[4:]):
        raise ValueError("expected 0/1 quality flags")
    return t_ms, fields


def record(port, output, duration):
    writer = csv.writer(output)
    writer.writerow([*HEADER.decode("ascii").split(","),
                     "t_monotonic_s", "nano_session", "nano_unwrapped_ms"])
    deadline = None if duration is None else time.monotonic() + duration
    last_flush = time.monotonic()
    session = 0
    millis_offset = 0
    previous_ms = None
    pending = b""
    discarding = True  # The port may open in the middle of a sample.
    samples = rejected = clipped = overruns = 0

    try:
        while deadline is None or time.monotonic() < deadline:
            chunk = port.read_until(size=MAX_LINE_BYTES)
            received = time.monotonic()
            if received - last_flush >= 1:
                output.flush()
                last_flush = received
            if not chunk:
                continue

            complete = chunk.endswith(b"\n")
            if discarding:
                discarding = not complete
                continue
            pending += chunk
            if len(pending) > MAX_LINE_BYTES:
                pending = b""
                discarding = not complete
                rejected += 1
                continue
            if not complete:
                continue

            line = pending.rstrip(b"\r\n")
            pending = b""
            if line.startswith(b"#"):
                print(line.decode("ascii", errors="replace"), file=sys.stderr)
                continue
            if line == HEADER:
                if previous_ms is not None:
                    session += 1
                    millis_offset = 0
                    previous_ms = None
                continue
            if line.startswith(b"t_ms,"):
                raise ValueError("incompatible wearable CSV header")
            try:
                t_ms, fields = parse_sample(line)
            except ValueError:
                rejected += 1
                continue

            if previous_ms is not None and t_ms < previous_ms:
                if previous_ms - t_ms > MILLIS_PERIOD // 2:
                    millis_offset += MILLIS_PERIOD
                else:
                    session += 1
                    millis_offset = 0
            previous_ms = t_ms
            writer.writerow([*fields, f"{received:.9f}", session, t_ms + millis_offset])
            samples += 1
            clipped += fields[4] == "1"
            overruns += fields[5] == "1"
    except KeyboardInterrupt:
        pass

    print(f"Recorded {samples} samples ({clipped} clipped, {overruns} overruns). "
          f"Rejected {rejected} malformed lines.", file=sys.stderr)
    return samples


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--port", required=True, help="serial device path")
    parser.add_argument("--output", required=True, type=Path, help="new CSV file")
    parser.add_argument("--duration", type=float, help="recording time in seconds")
    args = parser.parse_args()
    if args.duration is not None and (not math.isfinite(args.duration) or args.duration <= 0):
        parser.error("--duration must be a positive finite number")

    try:
        import serial
    except ImportError:
        parser.exit(1, "Install pySerial first (sudo apt install python3-serial on Raspberry Pi OS).\n")

    try:
        with serial.Serial(args.port, 115200, timeout=0.1, exclusive=True) as port:
            with args.output.open("x", encoding="ascii", newline="") as output:
                samples = record(port, output, args.duration)
    except (OSError, ValueError) as error:
        parser.exit(1, f"{error}\n")
    if not samples:
        parser.exit(1, "No wearable samples received. Check the port and firmware.\n")


if __name__ == "__main__":
    main()
