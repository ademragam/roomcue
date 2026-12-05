# Wearable — Track 2

Wearable motion sensing for Thermalguard. A BNO055 (acceleration + orientation)
is read by an Arduino Nano ESP32 over I²C. Firmware is developed in VS Code with
PlatformIO and the Arduino framework.

The current firmware is a blink test: the built-in LED is on for 200 ms and off
for 200 ms. This is a hackathon prototype; fall-detection accuracy has not been
validated.

## Build

With the PlatformIO CLI installed, from the repository root:

```sh
pio run --project-dir wearable
```

Or open `wearable/` in VS Code with the PlatformIO extension.

## Flash

Connect the Nano ESP32 over USB and select **PlatformIO → Upload** in VS Code.
Upload and LED behavior require a hardware check.

## Stream interface

Document the serial output format here once live readings exist: fields, units,
and what each timestamp represents (clock source and time basis). The agreed
contract for data sent to the Pi lives in [`../docs/`](../docs/).
