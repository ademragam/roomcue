# Environmental — Track 1

RoomCue uses LiDAR to estimate a person's location and infer their posture.
Thermal sensing with a Raythink EX100 is planned, with thermal data staying
on the device.

This is a hackathon prototype; fall-detection accuracy has not been validated.

## Contents

- [`lidar/`](lidar/) — person detection with a Slamtec RPLIDAR C1: scan the
  empty room once, subtract it from live scans, cluster what remains, and
  estimate position, visible cluster length and stillness. Includes a
  simulated room for testing without hardware. Setup and commands:
  [`lidar/README.md`](lidar/README.md).
- Thermal camera: not started yet.

## Stream interface

The [live LiDAR stream](../docs/environmental-to-pi.md) provides the status
used by the Pi. The [LiDAR README](lidar/README.md#stream-interface-recorded-csv)
documents the separate raw CSV recording format.
