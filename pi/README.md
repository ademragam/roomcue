# Pi — Shared fusion

RoomCue combines the [wearable](../wearable/) and [LiDAR](../environmental/)
streams on the shared Raspberry Pi 5. It aligns the streams using the Pi's
clock, flags a suspected fall locally, and can report it on the dashboard
or through the GPIO alarm. Notifications are planned.

Start with a simple rule-based baseline. Machine learning is a planned
extension. This is a hackathon prototype; fall-detection accuracy has not been
validated.

## Record the wearable

Connect the Nano ESP32 to the Pi over USB and close any serial monitor using
the same port. Install pySerial, then run from the repository root:

```sh
sudo apt install python3-serial
ls /dev/serial/by-id/
python3 pi/record_wearable.py --port /dev/ttyACM0 --output wearable-still-01.csv --duration 30
```

Replace `/dev/ttyACM0` with the Nano's device path. Prefer its
`/dev/serial/by-id/` path when available so it stays distinct from the LiDAR.
With no `--duration`, use Ctrl+C to finish. Use a new filename for each
recording. For single-activity trials, use separate files with the activity
in the filename, for example `wearable-walking-01.csv`.

The CSV keeps the six firmware fields and adds:

| Field | Meaning |
| --- | --- |
| `t_monotonic_s` | `time.monotonic()` on the Pi, in seconds since the host clock's arbitrary origin, when the complete serial line was received. Uses the same host clock as `lidar_test.py` when both run on the same Pi boot. USB buffering and scheduling can shift receive time relative to acquisition. |
| `nano_session` | Zero-based session number within this file. A repeated header after samples or a backward Nano timestamp that does not resemble a rollover starts a new session. |
| `nano_unwrapped_ms` | Boot-relative Nano milliseconds with observed 32-bit rollovers unwrapped within the current session. |

The recorder can attach after the Nano's startup header has already been
sent. It validates sample fields and reports diagnostics and quality counts on
stderr. The receive timestamps give a common time basis for the Pi logs.
Acquisition-time alignment between the sensor clocks is still pending.

## Run live fusion on the Pi

Power the Nano, connect it to the same WLAN as the Pi, and direct its UDP
stream to the Pi on port 5005. Stop any previous UDP receiver or LiDAR plot.
With the room map and test area already saved, run from the repository root
using the Python environment that has the LiDAR dependencies installed:

```sh
environmental/.venv/bin/python -B pi/live_fusion.py
```

By default, the runner opens `environmental/lidar/area.json` and uses a
0.60 m LiDAR extent threshold. Use `--area-file PATH`, `--long-extent METRES`
or `--udp-port PORT` to match a different demo setup.

The runner timestamps UDP datagrams on receipt with the Pi's monotonic clock
and uses the scan timestamp emitted by the LiDAR process on that same Pi.
Each trigger produces a JSON event with `status: "Sturzverdacht"`, the
LiDAR and wearable event timestamps, and the Nano timestamp in milliseconds.
The terminal shows the demo event. Press Ctrl+C to stop the receiver and LiDAR.

### Touchscreen dashboard

Start live fusion with the local dashboard enabled:

```sh
environmental/.venv/bin/python -B pi/live_fusion.py --dashboard-port 8080
```

Open `http://127.0.0.1:8080` in Chromium on the Pi and switch to full
screen. The dashboard fits the 1024 × 600 Waveshare touchscreen.
It shows each sensor's status, highlights motion while fusion is waiting for
a LiDAR hint, and shows a red alarm when fusion emits `Sturzverdacht`.
Tap **Cancel alarm** to clear that event on this browser. A new event
raises a new alarm. The dashboard listens on the Pi's loopback interface.
Notifications are planned.

To enable spoken alarms, put one or more short MP3 clips in a directory on
the Pi and start the same command with `--alarm-audio-dir /path/to/clips`.
Tap **Test voice alert** once in Chromium to allow sound playback and check
the audio output. Each new alarm plays one clip. With multiple clips, the
dashboard chooses at random and skips the clip it played last. Cancelling
an alarm stops playback. The clips play locally without an internet connection.

On the Pi 5, use `python3 -B pi/live_fusion.py --dashboard-port 8080
--gpio-alarm` to beep on GPIO 18 for about 5 seconds per new alarm
(eight 2 kHz beeps). With `--ml-alarm-after` only the long-lie alarm beeps;
the rule alarm then shows on the dashboard without sound.
This mode uses the Pi's `lgpio` package and the DFRobot FIT0449 speaker.
With the Pi powered off, connect the speaker's signal, power and ground
to physical pins 12, 1 and 6 respectively. Adjust the speaker's volume
with its onboard dial.

### Optional on-device ML score and long-lie alarm

Start the same command with `--ml-model pi/models/silentguard-logreg-20261206.json`.
The runner then computes a small logistic-regression score on the Pi every
second, over the last 2-second window of wearable and LiDAR data. The score
estimates whether a person lies on the floor inside the LiDAR area; it does
not tell a fall from lying down on purpose. The dashboard shows the score in
an extra row. Three windows in a row at 50 % or more show **On floor** there
and print an `ml_status` line to stderr. The person counts as up again after
two scored windows in a row below 50 %; windows that cannot be scored, such as
during a short wearable gap, do not end the episode.

On its own the score never raises the alarm (shadow mode). Add
`--ml-alarm-after 15` to raise the alarm when the person stays on the floor for
15 seconds after **On floor** appeared, so someone who gets up in time causes
no alarm. The alarm prints a `"Person liegt am Boden"` line with
`"source": "on-device AI"`, shows on the dashboard like the rule alarm and
beeps with `--gpio-alarm`. The rule-based fusion alarm stays unchanged.
The delay uses elapsed Pi time, including data gaps; raising an alarm still
requires a new valid window at or above the threshold.
Replaying the held-out recordings through this live code, the rule raised no
alarm in the 15 harmless runs with either 10 or 15 seconds. The longest
harmless floor episodes lasted 9 to 10 seconds (standing still, sitting on the
floor), so 15 seconds leaves a clearer margin. The recorded lying phases lasted
only 11 to 16 seconds, so the alarm after a longer lie was checked live, not in
the recordings.

`--ml-threshold 0.6` raises the score threshold from the model's 0.5 for both
**On floor** and the alarm; the dashboard marks the active threshold. The demo
on 6 December ran with `--ml-threshold 0.6 --ml-alarm-after 15`. In live tests
lying on the back or side raised the alarm after 15 seconds, lying down and
getting up after about 10 seconds raised none, and standing with arms hanging
stayed near 0 %. Two known false alarms remain: standing in the area holding a
phone in the hand that wears the wristband, and sitting on a chair in the area
with the hands on the thighs. The 2D LiDAR does not measure height, and the
wrist then looks as it does when lying, so keep seats out of the floor area.

The score needs `cluster_extent_m` and `cluster_still_s` in the LiDAR JSON
([stream interface](../docs/environmental-to-pi.md)). Without them the row
reports that the score is disabled. The model was fitted offline on 23 marked
recordings of two people in one room (controlled lying, sitting, bending,
picking up, walking and standing; no real falls). It is an experiment, not a
validated fall detector. Window rules and features match the offline
evaluation; a replay of all 23 recordings through this live path reproduced the
offline scores in every window.

### Replay a recording on the dashboard

If sensors are unavailable, replay a recorded run through the same fusion,
optional ML score (with `--ml-alarm-after` as live) and dashboard in real time. The dashboard labels the replay
with the recording name.

```sh
python3 -B pi/replay_dashboard.py ~/lidar-probe/your-recording \
  --dashboard-port 8080 --ml-model pi/models/silentguard-logreg-20261206.json --loop
```

The argument is the recording path without `-lidar.jsonl` / `-wearable.csv`.
`--speed 2` plays twice as fast.

## Demo fusion core

`fusion.py` provides a Python 3.10+ rule-based demo core. `AccelerationTrigger`
emits a motion event when acceleration magnitude rises above 3 g after a
sample at or below that threshold. `Fusion` reports `Sturzverdacht` when a subsequent
LiDAR hint rises within eight seconds, with a cluster present and both streams
updated within the last second. An already-active hint does not count as a
new cue. These thresholds have not been validated for fall detection.

Callers must supply validated samples with three finite acceleration axes
in m/s² and timestamps from the same Pi's `time.monotonic()` clock on the
same boot. Nano milliseconds are retained only as diagnostic metadata. Use
`wearable()` for wearable receive times, `motion_event()` for trigger events,
and `lidar()` for the JSON stream's timestamp and Boolean flags. Reset the
trigger after invalid or clipped samples; call `invalidate()` on a stream
fault.

The live runner uses the UDP wearable stream and the LiDAR JSON process.
The USB recorder remains available for capture. Run the core's offline checks
from the repository root:

```sh
python3 -B -m unittest discover -s pi -p 'test_*.py'
```

## Stream interfaces

This component consumes the stream contracts defined in [`../docs/`](../docs/).
Keep the time-alignment logic explicit about which clock each timestamp comes
from and how the two streams are aligned.
