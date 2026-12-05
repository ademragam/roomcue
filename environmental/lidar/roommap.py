"""Raumkarte (leerer Raum) aufnehmen, abziehen, Reste zu Personen clustern."""
import numpy as np

BIN_DEG = 0.5
N_BINS = int(360 / BIN_DEG)
NEIGHBOR_BINS = 2  # +-1 Grad


def to_bins(angles):
    return (np.asarray(angles) / BIN_DEG).astype(int) % N_BINS


class RoomMap:
    def __init__(self, background, margin_m=0.15, margin_rel=0.03, min_range_m=0.4):
        # background[k] = typische Distanz im Winkelbin k; 0 = nie ein Echo
        self.background = np.asarray(background, dtype=float)
        self.margin_m = margin_m
        self.margin_rel = margin_rel
        # Direkt am Lidar (Kabel, Halterung, Haende) steht im Einsatz niemand.
        self.min_range_m = min_range_m

    @classmethod
    def from_scans(cls, scans, **kw):
        per_bin = [[] for _ in range(N_BINS)]
        for angles, dists, _ in scans:
            for k, d in zip(to_bins(angles), dists):
                if d > 0:
                    per_bin[k].append(d)
        # Niedriges Perzentil statt Median: an Kanten (Tischbein vor Wand)
        # springt der Strahl zwischen nah und fern; die Karte soll "nah" kennen.
        bg = np.array([np.percentile(v, 10) if v else 0.0 for v in per_bin])
        # Zusaetzlich Minimum ueber die Nachbar-Bins: Punktabstand (~0.65 Grad)
        # ist groesser als ein Bin, Kanten wandern daher leicht.
        filled = np.where(bg > 0, bg, np.inf)
        smooth = np.minimum.reduce([np.roll(filled, s) for s in range(-NEIGHBOR_BINS, NEIGHBOR_BINS + 1)])
        bg = np.where(np.isfinite(smooth), smooth, 0.0)
        return cls(bg, **kw)

    def save(self, path):
        np.savez(path, background=self.background, bin_deg=BIN_DEG)

    @classmethod
    def load(cls, path, **kw):
        return cls(np.load(path)["background"], **kw)

    def coverage(self):
        return float(np.mean(self.background > 0))

    def foreground(self, angles, dists):
        """Maske der Punkte, die deutlich naeher sind als die Raumkarte."""
        angles, dists = np.asarray(angles), np.asarray(dists)
        bg = self.background[to_bins(angles)]
        bg = np.where(bg > 0, bg, np.inf)  # nie ein Echo -> jedes Echo ist neu
        margin = np.maximum(self.margin_m, self.margin_rel * dists)
        return (dists >= self.min_range_m) & (dists < bg - margin)


def polar_to_xy(angles, dists):
    """Draufsicht: y zeigt in Richtung 0 Grad (im Plot oben), x nach rechts.

    Der Lidar zaehlt Winkel im Uhrzeigersinn, daher x = sin, y = cos
    (sonst waere das Bild gespiegelt).
    """
    a = np.deg2rad(angles)
    return np.column_stack([dists * np.sin(a), dists * np.cos(a)])


def cluster(points, max_gap=0.30, min_points=5):
    """Single-Linkage: Punkte naeher als max_gap gehoeren zusammen.

    Bei 30-40 cm Hoehe sieht der Lidar zwei Beine; max_gap 0.30 m fasst sie
    zu einer Person zusammen.
    """
    n = len(points)
    if n == 0:
        return []
    d = np.linalg.norm(points[:, None, :] - points[None, :, :], axis=-1)
    adj = d < max_gap
    label = -np.ones(n, dtype=int)
    current = 0
    for i in range(n):
        if label[i] >= 0:
            continue
        stack = [i]
        label[i] = current
        while stack:
            j = stack.pop()
            for k in np.nonzero(adj[j] & (label < 0))[0]:
                label[k] = current
                stack.append(k)
        current += 1
    clusters = []
    for c in range(current):
        pts = points[label == c]
        if len(pts) >= min_points:
            clusters.append(describe(pts))
    return clusters


def describe(pts):
    centroid = pts.mean(axis=0)
    extent = float(np.max(np.linalg.norm(pts[:, None] - pts[None, :], axis=-1)))
    return {
        "n": len(pts),
        "x": float(centroid[0]),
        "y": float(centroid[1]),
        "extent": extent,
        "points": pts,
    }
