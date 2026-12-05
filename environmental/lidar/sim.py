"""Simulierter Lidar zum Testen ohne Hardware.

Raum 4 x 3 m, Lidar bei (0.5, 1.5). Mit person=True laeuft eine Person
(zwei Beine) durch den Raum, faellt nach ~8 s hin und bleibt liegen.
"""
import time

import numpy as np

ROOM = (-0.5, 3.5, -1.5, 1.5)  # xmin, xmax, ymin, ymax relativ zum Lidar
FALL_AT_S = 8.0
FALL_DURATION_S = 0.65


def _ray_box(theta):
    xmin, xmax, ymin, ymax = ROOM
    c, s = np.cos(theta), np.sin(theta)
    with np.errstate(divide="ignore"):
        tx = np.where(c > 0, xmax / c, np.where(c < 0, xmin / c, np.inf))
        ty = np.where(s > 0, ymax / s, np.where(s < 0, ymin / s, np.inf))
    return np.minimum(tx, ty)


def _ray_circles(theta, circles):
    d = np.full_like(theta, np.inf)
    u = np.column_stack([np.cos(theta), np.sin(theta)])
    for cx, cy, r in circles:
        b = u @ np.array([cx, cy])
        disc = b**2 - (cx**2 + cy**2 - r**2)
        hit = (disc >= 0) & (b > 0)
        t = b - np.sqrt(np.where(hit, disc, 0))
        d = np.where(hit & (t > 0), np.minimum(d, t), d)
    return d


def _person(t):
    walk_time = min(t, FALL_AT_S)
    x = 1.0 + 0.2 * walk_time
    y = -0.8 + 0.2 * walk_time
    step = 0.15 * np.sin(walk_time * 4)
    legs = [(x + step, y + 0.1, 0.06), (x - step, y - 0.1, 0.06)]
    if t < FALL_AT_S:
        return legs

    # Blend each body section from the closest leg into the lying silhouette.
    progress = min((t - FALL_AT_S) / FALL_DURATION_S, 1.0)
    body = [(x - 0.05 * i, y - 0.3 * i, 0.13) for i in range(6)]
    return [tuple(start + progress * (end - start) for start, end in zip(legs[i // 3], section))
            for i, section in enumerate(body)]


class SimLidar:
    def __init__(self, person=True, hz=8.0, points=500, seed=0):
        self.person = person
        self.hz = hz
        self.points = points
        self.rng = np.random.default_rng(seed)

    def info(self):
        return {"model": "SIM", "firmware": "-", "hardware": "-", "serial": "-"}

    def health(self):
        return "OK", 0

    def iter_scans(self):
        period = 1.0 / self.hz
        t0 = time.monotonic()
        next_scan = t0 + period
        angle_step = 360.0 / self.points
        base_angles = np.arange(self.points) * angle_step
        while True:
            time.sleep(max(0.0, next_scan - time.monotonic()))
            now = time.monotonic()
            next_scan = max(next_scan + period, now)
            angles = base_angles + self.rng.uniform(0, angle_step)
            theta = np.deg2rad(angles)
            d = _ray_box(theta)
            if self.person:
                d = np.minimum(d, _ray_circles(theta, _person(now - t0)))
            d = d + self.rng.normal(0, 0.01, d.shape)
            drop = self.rng.random(d.shape) < 0.03
            d[drop] = 0.0
            yield angles, d, np.full(d.shape, 47)

    def close(self):
        pass
