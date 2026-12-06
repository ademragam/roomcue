"""Local posture model preview. It never writes to the alarm state."""

from collections import deque
from dataclasses import dataclass
import json
import math
from statistics import median, pstdev

from fusion import GRAVITY

FEATURES = ("peak_g", "variation_g", "extent_median", "still_max",
            "geometry_missing", "relative_orientation")


@dataclass(frozen=True)
class Model:
    fill: tuple
    center: tuple
    scale: tuple
    beta: tuple

    @classmethod
    def load(cls, path):
        data = json.loads(path.read_text())
        if data.get("schema") != 1 or tuple(data.get("features", ())) != FEATURES:
            raise ValueError("unsupported ML model schema")
        vectors = [tuple(float(v) for v in data[key]) for key in ("fill", "center", "scale", "beta")]
        if [len(v) for v in vectors] != [6, 6, 6, 7] or not all(
            math.isfinite(number) for vector in vectors for number in vector
        ) or min(vectors[2]) <= 0:
            raise ValueError("invalid ML model coefficients")
        return cls(*vectors)

    def predict(self, features):
        logit = self.beta[0] + sum(
            coefficient * ((value if value is not None else fill) - center) / scale
            for value, fill, center, scale, coefficient in zip(
                features, self.fill, self.center, self.scale, self.beta[1:]
            )
        )
        return 1 / (1 + math.exp(-max(-40, min(40, logit))))


def direction(rows):
    average = [math.fsum(column) / len(rows) for column in zip(*(axes for _, axes in rows))]
    norm = math.hypot(*average)
    return tuple(value / norm for value in average) if norm > 1e-12 else None


class Preview:
    def __init__(self, model):
        self.model = model
        self.reset()

    def reset(self):
        self.wear = deque()
        self.scans = deque()
        self.reference_started = None
        self.reference = None
        self.first_scan = None
        self.next_end = None
        self.score = None
        self.positive_windows = 0

    def wearable(self, timestamp, axes):
        self.wear.append((timestamp, axes))
        if self.reference_started is None:
            self.reference_started = timestamp

    def lidar(self, timestamp, status):
        for field in ("cluster_extent_m", "cluster_still_s"):
            if field not in status:
                return
            value = status[field]
            if value is not None and (type(value) not in (int, float)
                                      or not math.isfinite(value) or value < 0):
                return
        if self.scans and timestamp <= self.scans[-1][0]:
            return
        self.scans.append((timestamp, status))
        if self.first_scan is None:
            self.first_scan = timestamp

    def tick(self, now):
        for stream in (self.wear, self.scans):
            while stream and stream[0][0] < now - 5:
                stream.popleft()

        if self.reference is None:
            if self.reference_started is None or now < self.reference_started + 2:
                return
            end = self.reference_started + 2
            initial = [row for row in self.wear if self.reference_started <= row[0] < end]
            self.reference = direction(initial) if len(initial) >= 20 else None
            if self.reference is None:
                self.reset()
                return

        if self.first_scan is None:
            return
        if self.next_end is None:
            self.next_end = max(self.reference_started + 2, self.first_scan) + 2
        if now < self.next_end + 0.2:
            return

        skipped = int(now - self.next_end - 0.2)
        if skipped:
            self.positive_windows = 0
            self.next_end += skipped
        end = self.next_end
        self.next_end += 1
        self.score = self.window(end)
        self.positive_windows = (self.positive_windows + 1
                                 if self.score is not None and self.score >= 0.5 else 0)

    def window(self, end):
        start = end - 2
        wear = [row for row in self.wear if start <= row[0] < end]
        scans = [row for row in self.scans if start <= row[0] < end]
        if len(wear) < 20 or len(scans) < 5:
            return None
        if any(rows[-1][0] - rows[0][0] < 1.5 for rows in (wear, scans)):
            return None
        times = [start, *(t for t, _ in wear), end]
        if max(b - a for a, b in zip(times, times[1:])) > 0.25:
            return None
        orientation = direction(wear)
        if orientation is None:
            return None
        relative = max(-1, min(1, math.fsum(a * b for a, b in zip(orientation, self.reference))))
        magnitudes = [math.hypot(*axes) / GRAVITY for _, axes in wear]
        extents = [row["cluster_extent_m"] for _, row in scans if row["cluster_extent_m"] is not None]
        still = [row["cluster_still_s"] for _, row in scans if row["cluster_still_s"] is not None]
        return self.model.predict((max(magnitudes), pstdev(magnitudes),
                                   median(extents) if extents else None,
                                   max(still) if still else None, float(not extents), relative))

    def status(self, now, fresh):
        self.tick(now)
        if not fresh:
            return {"state": "waiting", "score": None}
        if self.reference is None:
            return {"state": "calibrating", "score": None}
        if self.score is None:
            return {"state": "collecting", "score": None}
        state = "lying" if self.positive_windows >= 3 else "monitoring"
        return {"state": state, "score": round(self.score, 3)}
