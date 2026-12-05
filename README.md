# thermalguard
Offline fall detection using thermal silhouettes. Thermal data stays on the device. Built by chronex at KA:IGNITE.

## Project structure

The code is split by the two sensor tracks plus the shared Raspberry Pi, so each
track stays independently testable:

- [`wearable/`](wearable/) — **Track 2**: BNO055 motion firmware on an Arduino
  Nano ESP32 (PlatformIO).
- [`environmental/`](environmental/) — **Track 1**: thermal camera + LiDAR
  sensing.
- [`pi/`](pi/) — **Shared**: time-aligns both streams on the Raspberry Pi 5,
  flags suspected falls, drives dashboard/alarm/notification.
- [`docs/`](docs/) — **Shared**: stream interface contracts (formats, units,
  timestamp semantics) that both tracks agree on.

Each track folder has its own README.

## Wearable firmware

`wearable/` is the PlatformIO project for the Arduino Nano ESP32, using the
Arduino framework. The current firmware is a blink test: the built-in LED is on
for 200 ms and off for 200 ms. This is a hackathon prototype; fall-detection
accuracy has not been validated.

Open `wearable/` in VS Code with the PlatformIO extension. To build from the
repository root with the PlatformIO CLI installed:

```sh
pio run --project-dir wearable
```

To flash the board, connect the Nano ESP32 over USB and select **PlatformIO →
Upload** in VS Code. Upload and LED behavior require a hardware check.
