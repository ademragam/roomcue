# Wearable — Track 2

A DFRobot SEN0224 (LIS2DH) accelerometer on an Arduino Nano ESP32 streams
timestamped X/Y/Z acceleration over USB and, when configured, Wi-Fi UDP for
later data collection and ML. It replaces
the BNO055 and has no fused orientation output. Firmware uses PlatformIO and
the Arduino framework. No thresholds, derived motion features, velocity, or
fall decisions are computed on the wearable.

## Wiring

| SEN0224 | Nano ESP32 |
| --- | --- |
| VCC | 3V3 |
| GND | GND |
| SDA | A4 |
| SCL | A5 |

The scanner probes `0x18` (expected) and `0x19`, checks `WHO_AM_I = 0x33`,
and prefers `0x18` if both match. Measurement uses high-resolution +/-8 g
mode at 50 Hz. Each 12-bit count represents 4 mg.

## 3D-printed wrist enclosure

The [enclosure package](hardware/enclosure/README.md) contains editable
OpenSCAD sources, base and lid STL files, print orientations, assembly notes,
and selected fit/slicer diagrams. Dimensions are estimates for a first print;
physical fit has not been validated. Keep the sensor mounting orientation
consistent when recording data for later ML.

## Build and run

From `wearable/` with the PlatformIO CLI installed:
Build locally now; upload only after Berkan has finished the shared Nano USB
recording and explicitly handed the Nano over.

```sh
pio run
pio run --target upload
pio device monitor --baud 115200
```

Or open `wearable/` in VS Code with the PlatformIO extension and use Upload
and Serial Monitor. Only one monitor can open the USB port at a time. If DFU
upload returns `LIBUSB_ERROR_PIPE`, double-press RESET and retry. Firmware
starts without a USB serial host and announces the CSV header when a monitor
connects. Compile-time assertions
check the conversion at +/-1 g and both signed full-scale limits.

When opening the whole repository in VS Code, generate the IntelliSense
compilation database from the repository root:

```sh
pio run --project-dir wearable --target compiledb
```

The root `.vscode/settings.json` uses this database to resolve Arduino headers
with the actual compiler flags. Regenerate it after changing PlatformIO
configuration or switching machines. The generated file contains local paths
and is ignored by Git. If stale error marks remain, run **C/C++: Reset
IntelliSense Database** from the VS Code command palette.

## Wi-Fi and powerbank setup

The shared Nano must stay on its working USB firmware until Berkan finishes
the parallel USB recording and explicitly releases it. Building this branch
on a laptop is safe; do not upload or unplug the shared Nano before handover.

From `wearable/`, create a local configuration without replacing an existing one:

```sh
cp -n include/wifi_config.example.h include/wifi_config.h
```

Edit `include/wifi_config.h` locally: set `WIFI_SSID`, `WIFI_PASSWORD`,
`PI_ADDRESS` to the reachable IPv4 address of the Pi, and `UDP_PORT`.
The example address `192.168.4.1` is only a placeholder for a possible Pi
hotspot; confirm the actual address. The starting port is **5005**, still
to be coordinated with Berkan; the receiver must use the same port. An empty
SSID or invalid/unspecified Pi address disables Wi-Fi while USB stays usable.
With no local configuration file, the firmware builds in USB-only mode.

The local header is ignored by Git. It is never included in the PR. Compiled
firmware contains the configured credentials, so keep build artifacts local
as well. The mock tests use synthetic credentials, not a real network.

Both devices need to join the same reachable **2.4 GHz WLAN**. Mobile data
and internet access are unnecessary. A phone hotspot can work if it permits
device-to-device traffic; the planned offline demo uses a local Pi hotspot.
Check client isolation and the Pi receiver/firewall if no packets arrive.

After configuring, build with `pio run`. **Only after Nano handover**, upload
the firmware and check USB diagnostics for the assigned Nano IP and target
address/port. Then replace the USB data connection with power from a USB
powerbank. Sampling and Wi-Fi start without opening a serial monitor. The
green onboard LED means Wi-Fi is connected; it does not prove Pi reception.

Initial association is asynchronous, with no connection-wait loop. Automatic
reconnect is enabled and the main loop requests a retry at most once every
10 seconds while disconnected. Sensor reads and connected USB output keep
running. Failed UDP sends are dropped rather than queued for replay; the
socket is reset and the next sample can try again. Send-error USB diagnostics
are limited to once per second. Successful sends only confirm handoff to the
local network stack, not delivery to the Pi.

The receiver is Berkan/shared Pi work. For each datagram it should use the
existing `parse_sample` parser, add `time.monotonic()` immediately on reception,
and retain the six fields and quality flags in its recording. See the
[USB/UDP contract](../docs/wearable-to-pi.md).

## Laptop checks without the shared Nano

From `wearable/`, with a C++17-capable Clang compiler:

```sh
clang++ -std=c++17 -Wall -Wextra -Werror -I test/transport/fakes test/transport/test_firmware.cpp -o /tmp/thermalguard-wifi-test
/tmp/thermalguard-wifi-test
clang++ -std=c++17 -Wall -Wextra -Werror -DTEST_DISABLE_WIFI -I test/transport/fakes test/transport/test_firmware.cpp -o /tmp/thermalguard-usb-test
/tmp/thermalguard-usb-test
```

These compile the actual `src/main.cpp` against mock Arduino/Wire/Wi-Fi/UDP
interfaces. They check startup without a serial host, USB-only operation,
one complete header-free CSV datagram per sample, identical USB/UDP payloads,
quality flags, dropped/partial sends, continued sampling during disconnection,
bounded retry requests, and sending after simulated reconnection without USB.
They do not establish actual WLAN reachability or receiver performance.

## Joint acceptance test after Nano handover

1. Confirm the actual SSID, Pi IPv4 address, and matching UDP port locally;
   build and upload only after Berkan releases the Nano.
2. Start the Pi UDP receiver, unplug the USB data cable, and use the powerbank.
3. Record about 15 seconds of still and moving phases. Expect approximately
   50 parseable six-field datagrams per second, finite axes, changing values
   with movement, and recorded Pi monotonic receive times. Count packets on
   the Pi; the sensor `overrun` flag is not a network-loss counter.
4. Restart via the powerbank and confirm reception resumes without Serial.
   If time permits, interrupt Wi-Fi briefly and check automatic recovery.
5. Record LiDAR and Wearable together on the same Pi boot and inspect a
   clearly performed movement in both timelines. This checks timing for
   later fusion, not fall-detection accuracy.

Powerbank boot, real reconnect, Pi reception/rate, and joint recording are
pending. After owner-authorized upload, the Nano produced 507 valid USB
samples in 10 seconds and joined Wi-Fi with a valid IPv4 address. This does
not establish reception on the Pi.

## Live output

Diagnostics start with `#`. The CSV header and sample rows are:

```csv
t_ms,ax_m_s2,ay_m_s2,az_m_s2,clipped,overrun
32669,-1.294,-4.668,-9.767,0,0
```

USB emits diagnostics only with a serial connection. UDP emits only the data
line, without a header or diagnostics; both use the same formatted sample.
The first field is milliseconds since the Nano booted. The next three are
accelerations in the sensor axes in m/s², including gravity. At rest, gravity
should have magnitude approximately 9.80665 m/s². Negative values describe
axis direction. `clipped=1` means an axis is near saturation; `overrun=1`
means the sensor overwrote unread XYZ data. These flags describe measurement
quality, not whether a fall occurred. I²C errors omit the sample and print a
diagnostic. A data-ready check prevents repeating old samples; polling every
2 ms reduces missed data while output remains nominally 50 Hz.

See the [stream contract](../docs/wearable-to-pi.md) for exact fields, units,
clock source, rollover, and Pi time-alignment requirements. The six-column CSV
replaces the previous fourteen-column motion-feature stream.

## Later machine learning

Record these timestamped axis values as time series, retaining quality flags
and boot sessions. Label recording segments separately with the actual
activity, wrist placement, and whether a fall occurred. Features such as
magnitude, peaks, changes, and stillness can be computed later from the same
recordings. The eventual model determines its input windows and preprocessing;
no trained model or training recorder is included here.

No sensor-specific offset or scale calibration has been applied. Check stable
readings with each axis pointing up and down (near +/-g, other axes near zero)
before claiming measurement accuracy. The accelerometer cannot reliably
separate gravity from arbitrary wrist motion for velocity integration. This
hackathon prototype has no validated fall-detection accuracy.
