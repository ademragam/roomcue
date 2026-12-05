# Wearable → Pi: LIS2DH motion stream

Track 2 diagnostic/baseline stream over USB serial at 115200 baud.
The Arduino Nano ESP32 probes I²C addresses 0x18 and 0x19; 0x18 is expected.
The SEN0224 operates in high-resolution +/-8 g mode at 50 Hz.

## Framing

UTF-8/ASCII lines terminated by the Arduino serial newline. Ignore lines
starting with # (startup diagnostics and errors). After initialization, a CSV
header precedes sample rows; a reboot repeats diagnostics and the header.
There is no fall alarm or fused body posture in this stream.

```csv
t_ms,ax_m_s2,ay_m_s2,az_m_s2,norm_m_s2,norm_deviation_m_s2,change_m_s3,peak_m_s2,rms_m_s2,window_valid,still,impact_candidate,clipped,overrun
```

| Field | Unit/type | Meaning |
| --- | --- | --- |
| t_ms | unsigned 32-bit milliseconds | Nano millis() when the complete XYZ read finishes |
| ax_m_s2, ay_m_s2, az_m_s2 | m/s², signed decimal | Specific force in the sensor axes; gravity is not removed |
| norm_m_s2 | m/s² | sqrt(ax² + ay² + az²) |
| norm_deviation_m_s2 | m/s² | abs(norm - 9.80665), not linear acceleration |
| change_m_s3 | m/s³ | Norm of the difference between successive sensor-frame vectors, divided by elapsed time |
| peak_m_s2 | m/s² | Maximum norm in the last completed window |
| rms_m_s2 | m/s² | sqrt(Var(ax) + Var(ay) + Var(az)) in the last completed window |
| window_valid | 0/1 | Last completed window had at least 40 samples |
| still | 0/1 | Last completed valid window met the provisional rest rule |
| impact_candidate | 0/1 | Current norm >= 3 * 9.80665 m/s²; not a fall verdict |
| clipped | 0/1 | Any current axis is near full scale (absolute reading >= 8160 mg) |
| overrun | 0/1 | Sensor STATUS_REG reports unread XYZ data was overwritten |

## Time and rate

The clock source is the ESP32 boot-relative millis() clock, not UTC or an
external sensor clock. t_ms approximates acquisition by stamping I²C read
completion. Sensor sampling is asynchronous; it has no per-sample timestamp
in this firmware. Timing accuracy is limited by the 20 ms sampling interval,
polling, I²C transfer, and scheduler jitter. millis() wraps after about 49.7
days; elapsed intervals in firmware use unsigned subtraction.

Output is nominally 50 rows/s, one fresh XYZ sample per row. The data-ready
flag prevents retransmission of a stale sample. Errors or missed data reduce
the actual rate. On the Pi, record an independent monotonic receive timestamp
and track boot sessions, header repetitions, and rollover. Nano t_ms and Pi
receive time are different clocks: they must be aligned before sensor fusion.

## Windows and quality

Non-overlapping windows start at their first sample and complete after at
least 1000 ms. Window values are held until the next window completes, so
still can lag current motion by about one window. Before the first completed
valid window, window_valid and still are 0; window metrics start at 0.
Rest needs RMS < 0.15 m/s² and the mean norm within 0.1 g of one g.
Free fall is not treated as rest just because its vector is constant.

An I²C read error emits a # diagnostic, omits a sample, and resets feature
history. A gap exceeding 100 ms, clipping, or overrun also resets history.
The first sample after reset has change_m_s3 = 0 because no derivative is
available; window_valid = 0 until a fresh valid window completes. Clipped
or overrun samples are still emitted and flagged; do not treat their peaks
or derivatives as reliable measurements. Saturated peaks are lower bounds.

## Physical limits

These are measured accelerations and candidate features, not calibrated
velocity, displacement, or a validated fall detector. Gravity is not reliably
separable from wrist motion with only this accelerometer. Vector differences
also include rotation of the sensor axes, so change_m_s3 is not inertial jerk.
No sensor-specific offset/scale calibration has been applied. Thresholds must
be tuned on labelled data at the actual wrist placement; shared Pi logic
should combine environmental evidence before flagging a suspected fall.

This CSV replaces the earlier human-readable mg diagnostic output. No Pi
parser exists in the repository yet.
