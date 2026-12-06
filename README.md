<p align="center">
  <img src="docs/assets/roomcue-mark.svg" alt="" width="80" height="80" />
</p>

<p align="center">
  <img src="docs/assets/roomcue-banner.svg" alt="RoomCue. On-device alerts for possible falls." width="100%" />
</p>

<p align="center">
  <a href="https://youtu.be/7l30osM9UHA">
    <img src="https://i.ytimg.com/vi/7l30osM9UHA/maxresdefault.jpg" alt="" width="480" /><br />
    <strong>Watch the RoomCue demo on YouTube</strong>
  </a>
</p>

<p align="center">
  <strong>Team Chronex · KA:IGNITE 2026 · Edge AI</strong><br />
  A Raspberry Pi 5 combines room-scale LiDAR and wrist motion to flag a possible fall locally.
</p>

<p align="center">
  <a href="#hackathon-results">Results</a> ·
  <a href="#how-it-works">Architecture</a> ·
  <a href="#try-it">Get started</a> ·
  <a href="#project-guides">Project guides</a>
</p>

## Project status

| Available | What it does |
| --- | --- |
| [Rule-based demo on `main`](pi/README.md#run-live-fusion-on-the-pi) | Combines wrist motion and a LiDAR cue on the Pi. Shows alerts in the terminal and local touchscreen dashboard, with optional GPIO tone or spoken audio. |
| [LiDAR geometry](docs/environmental-to-pi.md) | Adds cluster extent and stillness to the live JSON stream. |
| [On-device ML and replay](pi/README.md#optional-on-device-ml-score-and-long-lie-alarm) | Runs a small logistic-regression model alongside the demo. Displays a floor score and can optionally alarm after an extended floor episode. Recorded runs can be replayed through the same pipeline. |
| [Hackathon handoff](docs/hackathon-vault/README.md) | Documents the hardware setup, evaluation, demo runbook and pitch figures. |

The prototype processes both streams on the Pi. The Nano and Pi communicate
over a local WLAN, and the dashboard runs in the Pi browser. Raythink EX100
thermal input and external notifications are planned.

## Hackathon results

**Live Pi trial, 6 December 2026.** The dashboard showed **Fall pattern**
after about **4 s** in a controlled back-lying trial and **3 s** in a
side-lying trial. A standing check showed **0%**. The rule-based alert fired
in **2 of 3** trials with a deliberate wrist trigger, about **7 s** after
the trigger in both successful trials.

**On-device compute.** The model scores a two-second window every second.
Feature extraction and scoring took **0.32 ms median** and **0.62 ms
maximum** per window in the Pi 5 benchmark. The Pi suite passes **26
unit tests**. Replay matched the offline score in **661 of 661 windows**
from the 23 recordings, with matching ML events in every run.

**Held-out evaluation.** The team recorded 23 controlled runs across two
participants in one room. The table counts a positive detection when the
first ML event began within the marked period lying on the floor.

| Evaluation split | Detected within lying phase | Everyday runs with an ML event |
| --- | ---: | ---: |
| Held-out rounds from the first participant | 6 / 6 | 2 / 9 |
| Separate second participant | 1 / 2 | 2 / 3 |

The separate participant's other lying trial triggered before the marked
phase. The recordings contain controlled lying, sitting and other everyday
movements. The results describe this setup, and real-world fall detection
remains unvalidated. The demo model was fitted to all 23 recordings. The
held-out results above come from separately trained evaluation models.

[Evaluation methods and results](docs/hackathon-vault/12-ML-Serienvergleich.md) ·
[Pitch chart](docs/hackathon-vault/ml-auswertung/grafiken/vergleich-verfahren.svg)

## How it works

```mermaid
flowchart LR
    W["LIS2DH + Nano ESP32<br/>Wrist acceleration at 50 Hz nominal"]
    L["Slamtec RPLIDAR C1<br/>Foreground clusters and stillness"]
    P["Raspberry Pi 5<br/>Timestamped sensor streams"]
    R["Rule-based fusion"]
    M["Logistic regression<br/>Shadow mode"]
    D["Local touchscreen dashboard"]
    A["Terminal and optional audio alert"]

    W -->|WLAN UDP| P
    L -->|USB · JSON status| P
    P --> R
    P --> M
    R -->|Possible-fall alert| D
    R --> A
    M -->|Lying-pattern score| D
    M -->|Optional long-lie alert| A

    classDef room fill:#E2F4EF,stroke:#39796F,color:#21453F
    classDef wrist fill:#FFF0DB,stroke:#A86A38,color:#5C371F
    classDef core fill:#F8E2EF,stroke:#A6537C,color:#5B2C45
    class L room
    class W wrist
    class P,R,M core
```

The live runner uses the Pi's monotonic clock for LiDAR scan timestamps and
wearable packet receipt. Acquisition-time synchronization remains open.
The demo rule pairs a rising acceleration above **3 g** with a fresh LiDAR
cue within **8 s**. With ML enabled, three consecutive scores at or above
**0.5** produce an experimental **On floor** indication. Two scored windows
below the active threshold end the floor episode. An optional long-lie alarm
raises an alert after a configured delay; the demo uses a 0.6 threshold and
15-second delay.

Read the [wearable stream contract](docs/wearable-to-pi.md) and
[LiDAR stream contract](docs/environmental-to-pi.md) for units and timestamp
semantics.

## Try it

Run commands from the repository root. The [LiDAR setup guide](environmental/lidar/README.md#setup)
covers the virtual environment and dependencies.

### Without hardware

With Python 3.10+:

```sh
python3 -B -m unittest discover -s pi -p 'test_*.py'
```

After installing the LiDAR dependencies:

```sh
environmental/.venv/bin/python -B environmental/lidar/lidar_test.py --sim info
```

### On the Raspberry Pi

Build and flash the firmware with [PlatformIO](https://platformio.org/).
Copy `wearable/include/wifi_config.example.h` to the Git-ignored
`wifi_config.h` and set the local WLAN and Pi address there. The default
UDP port is **5005**. Follow the [wearable guide](wearable/README.md) for
wiring and the [LiDAR guide](environmental/lidar/README.md#commands) to
record an empty room and save the test area.

```sh
environmental/.venv/bin/python -B pi/live_fusion.py --dashboard-port 8080
```

Open `http://127.0.0.1:8080` on the Pi. The [Pi guide](pi/README.md#touchscreen-dashboard)
covers the touchscreen, GPIO tone and browser audio.

### Enable the ML score

Append `--ml-model pi/models/silentguard-logreg-20261206.json` to the
live command. For a dashboard replay, provide a recording stem with matching
`-lidar.jsonl` and `-wearable.csv` files.
For the demo's long-lie alarm, also append `--ml-threshold 0.6 --ml-alarm-after 15`
to the live command. Without `--ml-alarm-after`, ML stays in shadow mode.

```sh
python3 -B pi/replay_dashboard.py /path/to/recording \
  --dashboard-port 8080 --ml-model pi/models/silentguard-logreg-20261206.json
```

Use the [Pi ML guide](pi/README.md#optional-on-device-ml-score-and-long-lie-alarm)
for setup and model behavior.

## Project guides

| Area | Guide |
| --- | --- |
| Wearable · Track 2 | [Firmware, wiring and WLAN](wearable/README.md) |
| Environmental · Track 1 | [LiDAR simulator, mapping and test areas](environmental/lidar/README.md) |
| Shared Pi | [Recording, fusion, dashboard and audio](pi/README.md) |
| Wrist enclosure | [OpenSCAD sources, STL files and fit checks](wearable/hardware/enclosure/README.md). Physical fit awaits a test print. |
| Interfaces | [Stream formats and clocks](docs/README.md) |
| Contributions | [Project and pull request conventions](AGENTS.md) |

**Team Chronex** · [Adem](https://github.com/ademragam) leads wearable sensing.
[Berkan](https://github.com/BerkanG2144) leads environmental sensing.
Both work on the Raspberry Pi and stream contracts.
