# Wearable → Pi: LIS2DH acceleration stream

Track 2 over USB serial at 115200 baud. The Arduino Nano ESP32 reads the
SEN0224 in high-resolution +/-8 g mode at 50 Hz, with expected I²C address
0x18 (0x19 is also probed). Only timestamped axis values and measurement
quality flags are emitted; preprocessing and fall decisions belong downstream.

## Framing and fields

Ignore diagnostic lines starting with `#`. A CSV header precedes sample rows;
a reboot repeats startup diagnostics and the header. Lines use the Arduino
serial newline. Field order is:

```csv
t_ms,ax_m_s2,ay_m_s2,az_m_s2,clipped,overrun
32669,-1.294,-4.668,-9.767,0,0
```

| Field | Unit/type | Meaning |
| --- | --- | --- |
| t_ms | unsigned 32-bit milliseconds | Nano millis() at complete XYZ read completion |
| ax_m_s2, ay_m_s2, az_m_s2 | signed decimal, m/s² | Acceleration/specific force in sensor axes, including gravity |
| clipped | 0/1 | Any current axis has absolute reading >= 8160 mg, near saturation |
| overrun | 0/1 | Sensor STATUS_REG reports unread XYZ data was overwritten |

Axis values are converted from signed high-resolution counts using 4 mg per
count and 9.80665 / 1000 m/s² per mg. No offset calibration, smoothing, gravity
subtraction, window features, thresholds, or classification is applied. Quality
flags are not labels for machine learning.

## Time and rate

The clock source is the ESP32 boot-relative millis() clock, not UTC or a
per-sample sensor clock. Read-completion timestamps approximate acquisition;
sensor sampling is asynchronous at nominally 20 ms intervals. Polling every
2 ms, I²C transfer, and scheduler jitter add timing uncertainty. millis() wraps
after approximately 49.7 days. Firmware computes polling intervals with
unsigned subtraction.

A data-ready check emits each fresh available XYZ sample once. Nominal output
is 50 rows/s; errors and overwritten samples reduce the actual rate. The Pi
should retain Nano timestamps, add its own monotonic receive timestamps, and
track boot sessions, repeated headers, and rollover. These clocks must be
aligned before combining wearable and environmental data.

## Measurement quality and later ML

An I²C read error emits a diagnostic and no sample row; no zero-valued sample
is substituted. Clipped and overrun rows are retained and flagged. The overrun
flag indicates loss, not the number of lost samples; timestamps can help
identify gaps. Saturated values cannot represent the full acceleration peak.
Keep quality information when recording or selecting training windows.

Label activities and fall events separately when collecting training data.
The eventual model defines its required windows and preprocessing. Raw axis
time series allow magnitude, peaks, changes, and stillness features to be
computed later. This stream contains no velocity or validated fall verdict.

Sensor-specific offset/scale calibration is pending. Gravity remains present,
so direct integration cannot provide reliable velocity during wrist rotation.

## Compatibility

This six-column CSV replaces the previous fourteen-column motion-feature CSV.
Consumers must use the current six-column format. For recording instructions
and the additional Pi timestamp fields, see [the Pi README](../pi/README.md).
