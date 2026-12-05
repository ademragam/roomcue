# Wearable — Track 2

A DFRobot SEN0224 (LIS2DH) accelerometer on an Arduino Nano ESP32 streams
timestamped X/Y/Z acceleration for later data collection and ML. It replaces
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

```sh
pio run
pio run --target upload
pio device monitor --baud 115200
```

Or open `wearable/` in VS Code with the PlatformIO extension and use Upload
and Serial Monitor. Only one monitor can open the USB port at a time. If DFU
upload returns `LIBUSB_ERROR_PIPE`, double-press RESET and retry. Firmware
waits for the USB serial connection before scanning. Compile-time assertions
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

## Live output

Diagnostics start with `#`. The CSV header and sample rows are:

```csv
t_ms,ax_m_s2,ay_m_s2,az_m_s2,clipped,overrun
32669,-1.294,-4.668,-9.767,0,0
```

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
