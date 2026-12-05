# Stream interfaces

Shared contracts between the sensor tracks and the Pi. This is the one place
both tracks must agree on. Per the development guidelines, document each stream's
data format, units, and what every timestamp represents — including its clock
source and time basis.

One file per stream. Suggested entries:

- `wearable-to-pi.md` — serial/network payload from the wearable (Track 2).
- `environmental-to-pi.md` — thermal/LiDAR payload from the environmental
  track (Track 1).

For each stream, record:

- **Transport:** e.g. USB serial, framing, baud rate.
- **Format:** field names, types, byte/JSON layout.
- **Units:** for every numeric field (e.g. acceleration in m/s², angles in
  degrees).
- **Timestamp:** what it marks, the clock source (sensor clock, ESP32 millis,
  Pi monotonic clock, wall clock), and the time basis (epoch, boot, …).
- **Rate:** nominal sample rate and any batching.

The [wearable LIS2DH stream](wearable-to-pi.md) defines the current USB serial
format, units, timing, and measurement-quality flags. The environmental contract
and Pi clock alignment remain to be implemented.
