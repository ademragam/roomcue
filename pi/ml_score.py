"""Optional fall-pattern score from a small logistic regression, computed live on the Pi.

Shadow mode: the score and its own suspicion events are reported next to the
rule-based fusion and never change the fusion alarm.

Windows match the offline evaluation from 2026-12-06: two seconds long, one
second apart, on a grid that starts when both streams have delivered a sample.
A window needs at least 20 valid wearable samples and five LiDAR scans, each
spanning at least 1.5 s, and no wearable gap above 0.25 s including its edges.
"""

from bisect import bisect_left
import json
import math
from pathlib import Path
import statistics

from fusion import GRAVITY

FEATURES = ("peak_g", "variation_g", "direction_x", "direction_y", "direction_z",
            "cluster_extent_median_m", "cluster_still_max_s", "geometry_missing")
SETTLE_SECONDS = 0.5  # wait for late LiDAR lines before closing a window


class MlModel:
    """Standardised logistic regression exported by the offline evaluation."""

    def __init__(self, spec):
        if spec.get("features") != list(FEATURES):
            raise ValueError("model features do not match this scorer")
        self.fill = self._vector(spec, "fill")
        self.center = self._vector(spec, "center")
        self.scale = self._vector(spec, "scale")
        self.coef = self._vector(spec, "coef")
        self.intercept = float(spec["intercept"])
        self.threshold = float(spec["threshold"])
        self.consecutive = int(spec["consecutive_windows"])
        self.window = float(spec["window_seconds"])
        self.stride = float(spec["stride_seconds"])
        self.max_gap = float(spec["max_wearable_gap_seconds"])
        self.min_wearable = int(spec["min_wearable_samples"])
        self.min_lidar = int(spec["min_lidar_scans"])
        self.min_span = float(spec["min_span_seconds"])
        numbers = (self.intercept, self.threshold, self.window, self.stride, self.max_gap, self.min_span)
        if (not all(map(math.isfinite, numbers)) or any(s <= 0 for s in self.scale)
                or not 0 < self.threshold < 1 or self.consecutive < 1
                or min(self.window, self.stride, self.max_gap, self.min_span) <= 0
                or self.min_wearable < 2 or self.min_lidar < 1):
            raise ValueError("invalid model parameters")
        self.name = str(spec.get("name", "model"))

    @staticmethod
    def _vector(spec, key):
        values = [float(v) for v in spec[key]]
        if len(values) != len(FEATURES) or not all(map(math.isfinite, values)):
            raise ValueError(f"model field {key!r} must hold {len(FEATURES)} finite numbers")
        return values

    @classmethod
    def load(cls, path):
        return cls(json.loads(Path(path).read_text()))

    def probability(self, features):
        logit = self.intercept
        for value, fill, center, scale, coef in zip(features, self.fill, self.center, self.scale, self.coef):
            if math.isnan(value):
                value = fill
            logit += coef * (value - center) / scale
        return 1 / (1 + math.exp(-max(-40.0, min(40.0, logit))))


def window_features(wearable, scans):
    """wearable: (t, ax, ay, az) in m/s²; scans: (t, extent_m|None, still_s|None)."""
    magnitudes = [math.sqrt(ax * ax + ay * ay + az * az) / GRAVITY for _, ax, ay, az in wearable]
    mean = [sum(sample[axis] for sample in wearable) / len(wearable) / GRAVITY for axis in (1, 2, 3)]
    norm = max(math.sqrt(sum(v * v for v in mean)), 1e-12)
    extents = [extent for _, extent, _ in scans if extent is not None]
    still = [value for _, _, value in scans if value is not None]
    return [max(magnitudes), statistics.pstdev(magnitudes), *(v / norm for v in mean),
            statistics.median(extents) if extents else math.nan,
            max(still) if still else math.nan, float(not extents)]


class MlScorer:
    """Collects live samples, closes windows once per second and tracks sustained scores."""

    def __init__(self, model, keep_history=False):
        self.model = model
        self.history = [] if keep_history else None  # (index, start, probability|None), for replays and tests
        self.wearable_samples = []  # (t, ax, ay, az), time-ordered
        self.scans = []  # (t, extent, still), time-ordered
        self.first_wearable = self.first_scan = None
        self.next_index = 0
        self.previous_index = None
        self.run_length = 0
        self.geometry_fields = None
        self.last = None  # dict for the dashboard
        self.events = []  # (window_end_t, probability)

    @property
    def origin(self):
        if self.first_wearable is None or self.first_scan is None:
            return None
        return max(self.first_wearable, self.first_scan)

    def wearable(self, t, axes):
        if self.wearable_samples and t < self.wearable_samples[-1][0]:
            return
        if self.first_wearable is None:
            self.first_wearable = t
        self.wearable_samples.append((t, *axes))

    def lidar(self, status):
        """status: parsed LiDAR JSON line. Returns False if it lacks the geometry fields."""
        has_fields = "cluster_extent_m" in status and "cluster_still_s" in status
        self.geometry_fields = has_fields
        if not has_fields:
            return False
        t = status["t_monotonic_s"]
        if self.scans and t < self.scans[-1][0]:
            return True
        extent, still = status["cluster_extent_m"], status["cluster_still_s"]
        valid = lambda v: v if isinstance(v, (int, float)) and math.isfinite(v) else None
        if self.first_scan is None:
            self.first_scan = t
        self.scans.append((t, valid(extent), valid(still)))
        return True

    def tick(self, now):
        """Close every window that ended at least SETTLE_SECONDS ago. Returns new events."""
        origin = self.origin
        new_events = []
        if origin is None:
            self._trim(now - self.model.window - SETTLE_SECONDS)
            return new_events
        model = self.model
        while origin + self.next_index * model.stride + model.window + SETTLE_SECONDS <= now:
            index = self.next_index
            self.next_index += 1
            start = origin + index * model.stride
            stop = start + model.window
            result = self._score(start, stop)
            if self.history is not None:
                self.history.append((index, start, result))
            if result is None:
                self.run_length = 0
                self.last = dict(window_end=stop, probability=None, sustained=0)
            else:
                probability = result
                above = probability >= model.threshold
                if above:
                    self.run_length = self.run_length + 1 if self.previous_index == index - 1 else 1
                else:
                    self.run_length = 0
                self.previous_index = index
                if self.run_length == model.consecutive:
                    self.events.append((stop, probability))
                    new_events.append((stop, probability))
                self.last = dict(window_end=stop, probability=probability, sustained=self.run_length)
            self._trim(start + model.stride)
        return new_events

    def _score(self, start, stop):
        model = self.model
        wt = [s[0] for s in self.wearable_samples]
        lt = [s[0] for s in self.scans]
        w0, w1 = bisect_left(wt, start), bisect_left(wt, stop)
        l0, l1 = bisect_left(lt, start), bisect_left(lt, stop)
        if w1 - w0 < model.min_wearable or l1 - l0 < model.min_lidar:
            return None
        if wt[w1 - 1] - wt[w0] < model.min_span or lt[l1 - 1] - lt[l0] < model.min_span:
            return None
        anchors = [start, *wt[w0:w1], stop]
        if max(b - a for a, b in zip(anchors, anchors[1:])) > model.max_gap:
            return None
        features = window_features(self.wearable_samples[w0:w1], self.scans[l0:l1])
        return model.probability(features)

    def _trim(self, keep_from):
        while self.wearable_samples and self.wearable_samples[0][0] < keep_from:
            self.wearable_samples.pop(0)
        while self.scans and self.scans[0][0] < keep_from:
            self.scans.pop(0)

    def snapshot(self, now, hold_seconds=15):
        """Small JSON-friendly status for the dashboard."""
        last = self.last or {}
        recent = bool(self.events) and now - self.events[-1][0] <= hold_seconds
        return dict(model=self.model.name, probability=last.get("probability"),
                    sustained=last.get("sustained", 0), needed=self.model.consecutive,
                    suspected=recent, geometry=self.geometry_fields,
                    event=self.events[-1][0] if self.events else None)
