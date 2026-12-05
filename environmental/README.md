# Environmental — Track 1

Environmental sensing for Thermalguard. A Raythink EX100 thermal camera provides
thermal images and a LiDAR sensor provides spatial data. The goal is to estimate
a person's location and infer their posture. Thermal data stays on the device.

This is a hackathon prototype; fall-detection accuracy has not been validated.

## Contents

- [`lidar/`](lidar/) — person detection with a Slamtec RPLIDAR C1: scan the
  empty room once, subtract it from live scans, cluster what remains, and
  estimate position, visible cluster length and stillness. Includes a
  simulated room for testing without hardware. Setup and commands:
  [`lidar/README.md`](lidar/README.md).
- Thermal camera: not started yet.

## Stream interface

So far the LiDAR code only records raw scans to CSV; the format, units and
timestamp semantics are documented in
[`lidar/README.md`](lidar/README.md#stream-interface-recorded-csv). The
contract for data sent to the Pi is not defined yet; it will live in
[`../docs/`](../docs/) as `environmental-to-pi.md`.
