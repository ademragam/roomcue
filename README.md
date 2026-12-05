<p align="center">
  <img src="docs/assets/thermalguard-mark.svg" alt="Thermalguard mark" width="104" height="104" />
</p>

<p align="center">
  <img src="docs/assets/thermalguard-banner.jpg" alt="Thermalguard. Room sensing meets wrist motion. An illustrated room with LiDAR points and thermal contours beside a wrist sensor." width="100%" />
</p>

<p align="center">
  <strong>A local fall-detection prototype by Team Chronex, built at KA:IGNITE.</strong><br />
  Designed to combine environmental sensing and wrist motion on a Raspberry Pi 5.
</p>

<p align="center">
  <a href="#the-idea">The idea</a> ·
  <a href="#how-it-fits-together">Architecture</a> ·
  <a href="#what-works-today">Project status</a> ·
  <a href="#try-it">Get started</a> ·
  <a href="#the-team">Team</a>
</p>

---

## The idea

A wrist sensor can capture sudden motion. A room sensor can add context about
position, visible body extent and stillness. Thermalguard explores how those
signals can support a local **suspected-fall** alert.

Processing is designed to run on the Raspberry Pi, with thermal data staying
on the device. Sensor operation and the demo fusion rules do not require a
cloud service. Thermal-camera integration is still planned.

> **Hackathon prototype.** The thresholds are experimental and fall-detection
> accuracy has not been validated. The Pi reports live demo alerts in the
> terminal and on the optional touchscreen dashboard, which can play local
> voice alerts. Notifications are planned.

## How it fits together

The sensor tracks remain independently testable. Solid connections are used
by the live demo. Dashed connections are planned.

```mermaid
flowchart LR
    L["RPLIDAR C1<br/>Position, extent, stillness"]
    T["Raythink EX100<br/>Thermal input planned"]
    W["SEN0224 / LIS2DH<br/>Nano ESP32 · 50 Hz"]
    P["Raspberry Pi 5<br/>Fusion and terminal alert"]
    D["Local touchscreen dashboard<br/>Optional voice alerts"]
    O["Notifications"]

    L -- "JSON status" --> P
    T -. "Planned" .-> P
    W -- "WLAN UDP" --> P
    P -- "Suspected-fall event" --> D
    P -. "Planned" .-> O

    classDef room fill:#E2F4EF,stroke:#39796F,color:#21453F
    classDef wrist fill:#FFF0DB,stroke:#A86A38,color:#5C371B
    classDef core fill:#F8E2EF,stroke:#A6537C,color:#5B2C45
    classDef planned fill:#F1EDF5,stroke:#897894,color:#4C4057,stroke-dasharray:5 5
    class L room
    class W wrist
    class P core
    class T,O planned
```

The wearable sends six fields: a Nano boot timestamp, three acceleration
axes in m/s², and clipping/overrun flags. USB and UDP use the same sample.
The live runner timestamps UDP datagrams on the Pi and uses the LiDAR JSON
timestamps from the same Pi clock. The USB recorder also uses the Pi's
monotonic clock. Acquisition-time alignment remains open.

Read the contracts: [wearable → Pi](docs/wearable-to-pi.md) and
[LiDAR → Pi](docs/environmental-to-pi.md).

## What works today

| Component | In the repository | Still to verify or build |
| :--- | :--- | :--- |
| **Wearable · Track 2** | SEN0224/LIS2DH acceleration at nominal 50 Hz, USB CSV, WLAN UDP and mock transport tests. The Pi received samples after a powerbank restart and after a hotspot interruption. | Receive-rate/loss measurements and calibration. |
| **LiDAR · Track 1** | Room mapping, foreground clusters, position/extent/stillness, configurable length threshold, saved test areas, JSON output and simulation. Initial joint captures reported below. | Fresh validation of the demo threshold and motion/cue timing in repeated trials. |
| **Thermal camera · Track 1** | Raythink EX100 selected for the planned thermal input. | Camera integration has not started. |
| **Shared Pi** | Timestamped USB recorder, live fusion of WLAN and LiDAR, terminal alerts and a [touchscreen dashboard](pi/README.md#touchscreen-dashboard) with optional voice alerts. | Notifications. |
| **Wrist enclosure** | Editable OpenSCAD sources, STL files and fit checks. | Physical print and hardware fit validation. |

An initial [joint Pi/WLAN trial report (PR #11)](https://github.com/ademragam/thermalguard/pull/11)
records UDP reception after a powerbank restart and paired LiDAR/wearable
captures. A follow-up replay of a controlled lie-down and arm movement
produced one alert 0.538 s after the wearable trigger. The live Pi trial
produced one alert after 5.29 s. In the subsequent seated control, the team
reported no additional alert. See the [Pi run instructions](pi/README.md).

The wearable currently uses the **LIS2DH accelerometer**, replacing the earlier
BNO055 plan. It measures acceleration including gravity; it does not provide
fused orientation or make fall decisions on the wrist.

## Try it

Run these commands from the repository root. Each track's README covers its
dependencies, hardware setup and additional checks.

### Check the fusion rules without hardware

With Python **3.10+**, using only the standard library:

```sh
python3 -B -m unittest discover -s pi -p 'test_*.py'
```

The six tests exercise motion-trigger arming, matching cues, stale streams,
expired events, duplicate/existing hints and out-of-order inputs. This checks
the demo logic, not detection accuracy. See the [Pi guide](pi/README.md).

### Build the wearable firmware

With [PlatformIO](https://platformio.org/) installed:

```sh
pio run --project-dir wearable
```

For WLAN, copy the example without overwriting an existing local configuration:

```sh
cp -n wearable/include/wifi_config.example.h wearable/include/wifi_config.h
```

Edit `wifi_config.h` locally with a reachable 2.4 GHz WLAN, the Pi's current
IPv4 address and a matching UDP port. The initial port is **5005**. The local
configuration and compiled firmware are Git-ignored; keep real credentials
out of the example. Without a valid local configuration, USB remains available.

Follow the [wearable guide](wearable/README.md) for wiring, upload, diagnostics
and powerbank checks. Coordinate use of the shared Nano before flashing it.

### Explore LiDAR without a sensor

Install the dependencies using the [LiDAR setup guide](environmental/lidar/README.md#setup),
activate that environment, then run:

```sh
python3 environmental/lidar/lidar_test.py --sim info
```

For room mapping, live plots, saved test areas and JSON streaming, see the
[LiDAR guide](environmental/lidar/README.md).

## Find your part of the project

| Folder | Start here |
| :--- | :--- |
| [`wearable/`](wearable/) | [Firmware, wiring and WLAN setup](wearable/README.md) |
| [`environmental/`](environmental/) | [Environmental track](environmental/README.md) and [LiDAR tools](environmental/lidar/README.md) |
| [`pi/`](pi/) | [Recording, clocks and demo fusion](pi/README.md) |
| [`docs/`](docs/) | [Stream formats, units and timestamp semantics](docs/README.md) |
| [`wearable/hardware/enclosure/`](wearable/hardware/enclosure/) | [Enclosure sources, STL files and fit checks](wearable/hardware/enclosure/README.md) |

<details>
<summary>See the wrist enclosure preview</summary>

![Slicer preview of the Thermalguard wrist enclosure](wearable/hardware/enclosure/slicer_preview.png)

The enclosure is a first-print design. Dimensions and hardware fit still
need a physical check; printing instructions are in the
[enclosure guide](wearable/hardware/enclosure/README.md).

</details>

## The team

Built by **Team Chronex** at **KA:IGNITE**.

- [Adem](https://github.com/ademragam) — wearable sensing, Track 2.
- [Berkan](https://github.com/BerkanG2144) — environmental sensing, Track 1.
- Shared Raspberry Pi and stream contracts — both tracks.

Work in a branch from `main`, keep each sensor track independently testable,
and describe the scope and checks in your PR. Completed PR branches are
deleted on GitHub and locally. See [AGENTS.md](AGENTS.md) for the project rules.
