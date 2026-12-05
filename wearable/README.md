# Wearable — Track 2

Wearable motion sensing for Thermalguard. A DFRobot SEN0224 (LIS2DH)
accelerometer is read by an Arduino Nano ESP32 over I²C. It replaces the BNO055
and provides acceleration including gravity, without fused orientation. Firmware
is developed in VS Code with PlatformIO and the Arduino framework.

The firmware probes `0x18` (expected) and `0x19`, verifies `WHO_AM_I = 0x33`,
and prefers `0x18` if both match. It uses high-resolution +/-8 g mode at 50 Hz
and streams timestamped XYZ values and motion features at nominally 50 Hz.
Failed I²C reads print an error instead of sample values. This is a hackathon
prototype; wrist thresholds and fall-detection accuracy have not been validated.

## Wiring

| SEN0224 | Nano ESP32 |
| --- | --- |
| VCC | 3V3 |
| GND | GND |
| SDA | A4 |
| SCL | A5 |

## Build

With the PlatformIO CLI installed, from the repository root:

```sh
pio run --project-dir wearable
```

Or open `wearable/` in VS Code with the PlatformIO extension.

Test the physics and motion logic without a sensor, from `wearable/`:

```sh
clang++ -std=c++11 -Wall -Wextra -Werror -I include test/motion_features_test.cpp -o /tmp/thermalguard-motion-features-test
/tmp/thermalguard-motion-features-test
```

The assert-based tests cover rest, free fall, rotation, impact peaks, missing
samples, timestamp rollover, and duplicate timestamps.

## Flash

Connect the Nano ESP32 over USB and select **PlatformIO → Upload** in VS Code.
Open the serial monitor at **115200 baud**. Firmware waits for the USB serial
connection before scanning. If DFU upload returns `LIBUSB_ERROR_PIPE`, double-press
RESET to enter upload mode and retry `pio run --target upload`. Open the monitor:

```sh
pio device monitor --baud 115200
```

Rotate the sensor: gravity should move between axes, with approximately
9.80665 m/s² along the vertical axis at rest. After about a second of stable
readings, `window_valid=1` and `still=1` should appear. Ordinary arm movements
can also trigger `impact_candidate`; it is not a fall alarm.

## Physics and accuracy

High-resolution +/-8 g readings use 4 mg per count; multiply by
`9.80665 / 1000` to convert mg to m/s². Total acceleration is
`norm = sqrt(ax² + ay² + az²)` and is independent of sensor orientation.
At rest its magnitude is approximately one g; in ideal free fall it approaches
zero. A supported accelerometer measures specific force, including the effect
of gravity. It does not directly measure velocity or position.

`norm_deviation = abs(norm - g)` measures departure from the one-g baseline.
It is **not** gravity-removed linear acceleration: different motion vectors
can have the same magnitude. `change = norm(a_now - a_previous) / dt` describes
changes in the sensor frame, including rotation of the gravity vector. It is
**not** inertial translational jerk. No velocity or distance is integrated:
without orientation and gravity separation, integration accumulates drift.

Each completed one-second window provides a peak norm and RMS variation
`sqrt(Var(ax) + Var(ay) + Var(az))`. This variation is computed around the
window mean, without claiming that the mean is the gravity vector. A window
needs at least 40 samples. Rest requires RMS below 0.15 m/s² and a mean norm
within 0.1 g of one g. A 3 g sample marks an impact candidate. These are
provisional constants in `include/motion_features.h`, not medical thresholds.
Gaps over 100 ms, I²C errors, clipping, or overrun reset window history.

No offset or scale calibration has been applied to this individual sensor.
Before tuning thresholds, record stable readings in all six orientations
(each axis pointing up and down); check opposing readings near +/-g and
near-zero transverse axes. Offset and scale errors need calibration before
claiming measurement accuracy. Near +/-8 g per-axis saturation, peaks become
lower bounds. A wrist can remain still while the body moves, or move abruptly
without a fall.

## Rules before machine learning

Keep collecting the raw axes together with these features. Start with the
explicit impact candidate and rest measurements as a baseline, then combine
wearable and environmental evidence on the shared Pi for a suspected fall.
Use labelled recordings from the actual wrist placement to tune thresholds
and compare later ML models against that baseline. Anomaly detection identifies
unusual motion; it does not establish that a fall occurred.

## Stream interface

Diagnostics start with `#`; the header and samples use CSV. Fields include
boot-relative timestamps, sensor-frame accelerations in m/s², motion features,
and quality flags. The output replaces the old human-readable mg lines.
No existing Pi parser consumes that old format in this repository.

See the complete [wearable stream contract](../docs/wearable-to-pi.md) for
field order, units, timestamp semantics, quality flags, and window timing.
Time alignment and the combined fall decision remain shared Pi work.
