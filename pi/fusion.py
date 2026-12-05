"""Demo motion events and temporal fusion; no sensor I/O or trained model."""

from dataclasses import dataclass
import math

GRAVITY = 9.80665


@dataclass(frozen=True)
class MotionEvent:
    t_monotonic_s: float
    nano_t_ms: int | None = None


class AccelerationTrigger:
    def __init__(self, threshold=3 * GRAVITY):
        if not math.isfinite(threshold) or threshold <= 0:
            raise ValueError("threshold must be positive and finite")
        self.threshold = threshold
        self.reset()

    def reset(self):
        self.above = None  # Observe a low sample before arming, also after a fault.

    def sample(self, t_monotonic_s, nano_t_ms, axes):
        above = math.hypot(*axes) > self.threshold
        rising = above and self.above is False
        self.above = above
        return MotionEvent(t_monotonic_s, nano_t_ms) if rising else None


class Fusion:
    def __init__(self, window_seconds=8, stale_seconds=1):
        if any(not math.isfinite(v) or v <= 0 for v in (window_seconds, stale_seconds)):
            raise ValueError("window and freshness must be positive and finite")
        self.window_seconds = window_seconds
        self.stale_seconds = stale_seconds
        self.last_wearable = self.last_lidar = None
        self.hint = None
        self.pending = None
        self.last_event = None

    def fresh(self, timestamp, now):
        return timestamp is not None and math.isfinite(timestamp) and 0 <= now - timestamp <= self.stale_seconds

    def tick(self, now):
        if not math.isfinite(now) or now < 0:
            raise ValueError("invalid monotonic clock")
        if not self.fresh(self.last_lidar, now):
            self.hint = None
        if self.pending and (now > self.pending.t_monotonic_s + self.window_seconds or
                             not self.fresh(self.last_wearable, now) or
                             not self.fresh(self.last_lidar, now)):
            self.pending = None

    def invalidate(self, stream):
        self.pending = None
        if stream == "wearable":
            self.last_wearable = None
        elif stream == "lidar":
            self.last_lidar = None
            self.hint = None
        else:
            raise ValueError("unknown stream")

    def wearable(self, timestamp, now):
        self.tick(now)
        if not self.fresh(timestamp, now) or (self.last_wearable is not None and timestamp < self.last_wearable):
            return False
        self.last_wearable = timestamp
        return True

    def motion_event(self, event, now):
        self.tick(now)
        if not self.fresh(event.t_monotonic_s, now):
            return
        if self.last_event is not None and event.t_monotonic_s <= self.last_event:
            return
        self.last_event = event.t_monotonic_s
        if self.pending is None and self.fresh(self.last_wearable, now) and self.fresh(self.last_lidar, now):
            self.pending = event

    def lidar(self, timestamp, cluster_present, lidar_hint, now):
        self.tick(now)
        if type(cluster_present) is not bool or type(lidar_hint) is not bool:
            raise ValueError("LiDAR flags must be booleans")
        if not self.fresh(timestamp, now) or (self.last_lidar is not None and timestamp <= self.last_lidar):
            return None
        rising = lidar_hint and self.hint is False
        self.last_lidar = timestamp
        self.hint = lidar_hint
        if rising and cluster_present and self.pending:
            event = self.pending
            if event.t_monotonic_s <= timestamp <= event.t_monotonic_s + self.window_seconds:
                self.pending = None
                return {"status": "Sturzverdacht", "t_monotonic_s": timestamp,
                        "motion_t_monotonic_s": event.t_monotonic_s, "nano_t_ms": event.nano_t_ms}
        return None
