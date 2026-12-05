# Wearable → Pi: LIS2DH acceleration stream

Track 2 uses USB serial at 115200 baud or UDP on the same local WLAN.
The Nano ESP32 reads the SEN0224 in high-resolution +/-8 g mode at 50 Hz,
with expected I²C address 0x18 (0x19 is also probed). Only timestamped axis
values and measurement-quality flags are emitted; preprocessing and fall
decisions belong downstream.

## USB framing

Ignore diagnostic lines starting with `#`. A CSV header precedes sample rows
when a serial host connects; reconnecting Serial repeats the header. The Nano
starts and samples even without a USB host. Lines use the Arduino serial
newline. Field order is:

```csv
t_ms,ax_m_s2,ay_m_s2,az_m_s2,clipped,overrun
32669,-1.294,-4.668,-9.767,0,0
```

## UDP framing and destination

Send to the reachable IPv4 address of the Pi on **UDP port 5005** initially.
Both ends must use the same port; confirm the actual Pi address and receiver
port before flashing. The example hotspot IP is not a verified deployment IP.
Nano and Pi join the same local 2.4 GHz WLAN; a Pi hotspot is planned for the
offline demo. Internet/mobile data are not required.

Each valid sensor read generates exactly one ASCII CSV data line per
datagram, with the same six fields as USB. **No header or diagnostics** are
sent by UDP. Firmware currently omits the trailing newline; receivers may
accept an optional CR/LF terminator. Example packet:

```text
12340,0.120,-0.340,9.780,0,0
```

USB and UDP use the same already-formatted sample; neither path rereads
the sensor. Wi-Fi disconnection does not stop sampling or connected USB
output. Offline or failed UDP samples are dropped, never queued and replayed
after reconnection. A successful send indicates local socket acceptance,
not acknowledgement from the Pi. UDP can lose, duplicate, or reorder packets.

The existing `pi/record_wearable.py` CLI records USB, not UDP. Berkan prepares
the UDP receiver using its `parse_sample` validator. Count valid datagrams
per host-monotonic interval to measure the received rate separately from the
sensor overrun flag.

## Fields and units

| Field | Unit/type | Meaning |
| --- | --- | --- |
| t_ms | unsigned 32-bit milliseconds | Nano millis() at complete XYZ read completion |
| ax_m_s2, ay_m_s2, az_m_s2 | signed decimal, m/s² | Acceleration/specific force in sensor axes, including gravity |
| clipped | 0/1 | Any current axis has absolute reading >= 8160 mg, near saturation |
| overrun | 0/1 | Sensor STATUS_REG reports unread XYZ data was overwritten; not a UDP loss counter |

Axis values are converted from signed high-resolution counts using 4 mg per
count and 9.80665 / 1000 m/s² per mg. No offset calibration, smoothing, gravity
subtraction, window features, thresholds, or classification is applied.
Quality flags are retained in UDP packets and are not labels for ML.

## Time and rate

The clock source is the ESP32 boot-relative millis() clock, not UTC or a
per-sample sensor clock. Read-completion timestamps approximate acquisition;
sensor sampling is asynchronous at nominally 20 ms intervals. Polling every
2 ms, I²C transfer, and scheduler jitter add timing uncertainty. millis() wraps
after approximately 49.7 days; firmware polling and retry intervals use
unsigned subtraction. The timestamp restarts after a Nano reboot.

A data-ready check emits each fresh available sample once. Nominal sensor
rate is 50 Hz; sensor overruns, failed sends, and network loss may reduce the
received rate. The Pi retains all six fields and adds `t_monotonic_s` using
`time.monotonic()` immediately after a complete USB line or UDP datagram is
received. This is the same Pi host clock used by the live LiDAR stream, when
both run on the same Pi and the same system boot. Keep Nano time for ordering
and diagnostics, taking UDP reordering and reboot/rollover ambiguity into
account.

These are receive timestamps. USB/WLAN buffering and scheduling shift them
relative to the actual measurement instant. No network clock sync is needed
to compare same-Pi receive times, but acquisition-time alignment is still
approximate and must be checked in a joint recording. Do not compare host
monotonic timestamps across different Pi boots or different computers.

## Measurement quality and later ML

An I²C error emits a connected-USB diagnostic and no sample row/datagram.
No zero-valued sample is substituted. Saturation cannot represent the full
acceleration peak. The overrun flag reports sensor data loss, not the number
of lost samples and not network loss. Preserve quality flags and label
activities/fall events separately when collecting data.

Raw axis time series allow magnitude, peaks, changes, and stillness features
to be computed later. No velocity or validated fall verdict is provided.
Sensor-specific offset/scale calibration is pending. Gravity remains present,
so direct integration cannot provide reliable velocity during wrist rotation.

## Compatibility and test status

The six-column payload remains compatible with the existing USB parser.
The earlier fourteen-column motion-feature stream is obsolete. See
[the wearable README](../wearable/README.md) for local Wi-Fi setup and the
post-handover acceptance checklist, and [the Pi README](../pi/README.md) for
USB recording and additional host timestamp fields.

Laptop firmware builds and mock transport/reconnection checks passed. After
owner-authorized upload, live USB samples and Wi-Fi association with a valid
IPv4 address were verified on the Nano. Powerbank boot, UDP reception/rate,
Wi-Fi outage recovery, and joint Pi/LiDAR recording remain pending.
