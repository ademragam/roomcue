# thermalguard
Offline fall detection using thermal silhouettes. Thermal data stays on the device. Built by chronex at KA:IGNITE.

## Wearable firmware

`Ka_ignite/` is the PlatformIO project for the Arduino Nano ESP32, using the
Arduino framework. The current firmware is a blink test: the built-in LED is on
for 200 ms and off for 200 ms. This is a hackathon prototype; fall-detection
accuracy has not been validated.

Open `Ka_ignite/` in VS Code with the PlatformIO extension. To build from the
repository root with the PlatformIO CLI installed:

```sh
pio run --project-dir Ka_ignite
```

To flash the board, connect the Nano ESP32 over USB and select **PlatformIO →
Upload** in VS Code. Upload and LED behavior require a hardware check.
