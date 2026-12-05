# Joint LiDAR and wearable WLAN capture on the Pi

The Nano ESP32 with LIS2DH ran from a USB power bank and sent six-field CSV samples to the Pi over UDP port 5005. The Pi received samples after the power-bank restart and recorded them alongside the RPLIDAR C1. The capture stamped UDP packets on arrival with the Pi's monotonic clock. LiDAR records use the same Pi clock, so the two logs can be compared on a common time axis.

## Setup

- Put the Nano and Pi on the same WLAN. Configure the Nano with the Pi's current address and matching UDP port using the ignored Wi-Fi config file. See [Wi-Fi firmware PR #7](https://github.com/ademragam/thermalguard/pull/7).
- Calibrate the LiDAR with the area empty. Include the empty chair in the room map if the chair is placed inside the test area.
- Run the LiDAR headless for the joint 35-second recording. These trials used a 0.60 m cluster extent threshold and the default five-second stillness setting.

```sh
timeout -s INT 35s python3 environmental/lidar/lidar_test.py live \
  --no-plot --area-file environmental/lidar/area.json --long-extent 0.60 --json
```

When this command reaches the scheduled limit, exit status 124 is expected. Start the UDP capture alongside it. Keep the two logs paired by their run ID.

## Results from 5 December 2026

| Trial ID | Scenario | LiDAR scans | Scans with a LiDAR hint |
| --- | --- | ---: | ---: |
| `20261205-170740` | Lying trial | 327 | 17 |
| `20261205-171109` | Sitting with legs extended | 328 | 0 |

Times below are relative to the first wearable sample in each trial.

- **Lying trial.** The first hint rose at about 33.1 s and was still active at the last LiDAR sample. The transition has not been matched to a confirmed posture or movement.
- **Sitting trial.** The first LiDAR sample arrived at about 2.4 s. Clusters were present from about 6.9 to 9.9 s and 22.9 to 26.0 s. The wearable log contained 1,770 valid samples.

The paired logs are named `lidar-wlan-<trial ID>.jsonl` and `wearable-wlan-<trial ID>.csv`. The recordings and room calibration files are stored locally on the test hardware.

## Next check

Repeat the lying run with the same room map and position. Start outside the area, enter after five seconds, lie down, and stay down until the 35-second capture has ended. Compare the hint's rising edge with the wearable movement timestamp before evaluating the timing rule in the [Pi fusion core](../pi/README.md).
