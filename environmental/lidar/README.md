# LiDAR person detection (Track 1)

Detects a person as the difference between a live 2D LiDAR scan and a scan of
the empty room. Hardware: Slamtec RPLIDAR C1 over USB (CP210x, 460800 baud),
mounted about 30–40 cm above the floor. Prototype only: thresholds are
estimates, and no detection accuracy has been validated.

## Setup

From `environmental/`:

```
python3 -m venv .venv
.venv/bin/pip install -r requirements.txt
source .venv/bin/activate
```

The user needs access to the serial port (`dialout` group on Linux). PyQt6 is
only needed for the live plot window; use `live --no-plot` without it.

## Commands

Run from `environmental/`. Add `--sim` (before the command) to use a
simulated room instead of hardware; `--port` defaults to `/dev/ttyUSB0`.

| Command | Purpose |
|---|---|
| `python lidar/lidar_test.py info` | Device info, health, points per rotation |
| `python lidar/lidar_test.py scan-room` | Scan the empty room, write `lidar/room_map.npz` |
| `python lidar/lidar_test.py live [--no-plot]` | Live detection: clusters, length and stillness |
| `python lidar/lidar_test.py live --select-area` | Draw a rectangle around the test area with the left mouse button to limit detection |
| `python lidar/lidar_test.py record --label <name>` | Record raw scans to CSV in `data/lidar/` |

## How detection works

1. **Room map:** 10th-percentile distance per 0.5° bin over 40 rotations of the empty room, then the minimum over ±1° (robust at object edges).
2. **Foreground:** points at least `max(0.15 m, 3 % of distance)` closer than the room map and at least 0.4 m (`--min-range`) from the LiDAR.
3. **Clusters:** points closer than 0.30 m are linked (two legs become one person); clusters need at least 5 points.
4. **Smoothing:** position and length of the largest cluster over a 1.5 s window.
   Median length > 0.8 m is treated as elongated. Position spread below 0.08 m counts as still.
5. **LiDAR cue:** An elongated, still cluster produces a cue after `--hint-after` (5 s).
   A seated person with extended legs can produce the same cue as a lying person.
   A fall decision requires additional evidence, such as a motion event from the wearable.

Known limitation: a person lying along the LiDAR's line of sight shows only
their near end, so their length is underestimated.

## Stream interface: recorded CSV

One row per measured point. File name: `lidar_<YYYYmmdd_HHMMSS>_<label>.csv`.

| Column | Unit | Meaning |
|---|---|---|
| `t` | s | Unix epoch time (`time.time()`, wall clock of the recording machine) when the full rotation had been received. All points of one rotation share this value; it marks the **end** of the rotation (~0.1 s long at 10 Hz). Not monotonic: keep the clock synced (NTP or Pi as time source) when aligning with other streams. |
| `rotation` | – | Rotation index, starting at 0 per file |
| `angle_deg` | ° | Angle in the LiDAR frame, 0–360, clockwise as reported by the device |
| `dist_m` | m | Distance; `0` means no valid return |
| `quality` | – | Signal quality reported by the device (0–63) |
| `label` | – | Label given with `--label` |

The room map (`room_map.npz`) holds `background` (720 distances in m, 0 = no
return) and `bin_deg` (0.5). It is specific to the room and LiDAR position and
is not committed.
