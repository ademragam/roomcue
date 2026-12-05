# Pi — Shared fusion

Runs on the shared Raspberry Pi 5. Receives both sensor streams
([`../wearable/`](../wearable/) and [`../environmental/`](../environmental/)),
time-aligns them, combines the signals to flag a suspected fall locally, and
passes the result to the dashboard, alarm, and notification components.

Start with a simple rule-based baseline. Machine learning is a planned
extension. This is a hackathon prototype; fall-detection accuracy has not been
validated.

No code yet.

## Stream interfaces

This component consumes the stream contracts defined in [`../docs/`](../docs/).
Keep the time-alignment logic explicit about which clock each timestamp comes
from and how the two streams are aligned.
