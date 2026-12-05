# Pi — Shared fusion

Runs on the shared Raspberry Pi 5. Receives both sensor streams
([`../wearable/`](../wearable/) and [`../environmental/`](../environmental/)),
time-aligns them, combines the signals to flag a suspected fall locally, and
passes the result to the dashboard, alarm, and notification components.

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
Sensor-clock alignment and live fusion wiring are still pending.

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

The module is not connected to UDP, USB, the LiDAR process, or alarms yet.
Run the offline checks from the repository root:

```sh
python3 -B -m unittest discover -s pi -p 'test_*.py'
```

## Stream interfaces

This component consumes the stream contracts defined in [`../docs/`](../docs/).
Keep the time-alignment logic explicit about which clock each timestamp comes
from and how the two streams are aligned.
