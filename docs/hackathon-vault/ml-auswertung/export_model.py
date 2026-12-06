#!/usr/bin/env python3
"""Export the live logistic-regression model (all 23 accepted marked runs) as JSON.

Same features, labels, standardisation, class balancing and L2 penalty as
eval_supervised.py. The evaluated numbers in note 12 come from the held-out
splits there; this exported model uses all runs and has no separate test.

    python3 -B ml-auswertung/export_model.py "$HOME/lidar-probe" OUTPUT.json
"""

import json
from pathlib import Path
import subprocess
import sys
import tempfile

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
import eval_supervised as ev  # noqa: E402

FEATURES = ["peak_g", "variation_g", "direction_x", "direction_y", "direction_z",
            "cluster_extent_median_m", "cluster_still_max_s", "geometry_missing"]


def load_runs(data):
    manifest = list(ev.accepted_runs(data))
    with tempfile.TemporaryDirectory() as source:
        for name in ("live_fusion", "fusion", "record_wearable", "dashboard"):
            contents = subprocess.check_output(
                ["git", "-C", str(ev.REPO), "show", f"{ev.FUSION_REV}:pi/{name}.py"])
            (Path(source) / f"{name}.py").write_bytes(contents)
        sys.path.insert(0, source)
        from live_fusion import LiveInputs
        return [ev.read_run(data, LiveInputs, *record) for record in manifest]


def fit(x, y):
    """Mirror of ev.fit_logistic, returning its parameters."""
    fill = np.nanmedian(x, axis=0)
    x = np.where(np.isnan(x), fill, x)
    center, scale = x.mean(axis=0), x.std(axis=0)
    scale[scale < 1e-12] = 1
    design = np.column_stack((np.ones(len(x)), (x - center) / scale))
    weights = len(y) / (2 * np.bincount(y)[y])
    penalty = np.diag([0, *([1] * (design.shape[1] - 1))])
    beta = np.zeros(design.shape[1])
    for _ in range(50):
        prob = 1 / (1 + np.exp(-np.clip(design @ beta, -40, 40)))
        step = np.linalg.solve((design.T * (prob * (1 - prob) * weights)) @ design + penalty,
                               design.T @ ((prob - y) * weights) + penalty @ beta)
        beta -= step
        if np.linalg.norm(step) < 1e-8:
            break
    return fill, center, scale, beta


def main():
    data, output = Path(sys.argv[1]).expanduser(), Path(sys.argv[2])
    runs = load_runs(data)
    labeled = [w for run in runs for w in run.windows if w[2] is not None]
    x = np.array([w[4] for w in labeled])
    y = np.array([w[2] for w in labeled])
    fill, center, scale, beta = fit(x, y)
    spec = {
        "name": "silentguard-logreg-20261206",
        "trained_on": f"{len(runs)} accepted marked runs (Berkan 18, Adem 5), "
                      f"{len(y)} labelled windows, {int(y.sum())} lying",
        "note": "Hackathon prototype, shadow mode only. Not validated fall detection.",
        "features": FEATURES,
        "fill": fill.tolist(), "center": center.tolist(), "scale": scale.tolist(),
        "intercept": float(beta[0]), "coef": beta[1:].tolist(),
        "threshold": 0.5, "consecutive_windows": 3,
        "window_seconds": 2.0, "stride_seconds": 1.0, "max_wearable_gap_seconds": 0.25,
        "min_wearable_samples": 20, "min_lidar_scans": 5, "min_span_seconds": 1.5,
    }
    output.write_text(json.dumps(spec, indent=1) + "\n")
    print(f"{output}: {spec['trained_on']}")
    print("standardised coefficients:", ", ".join(f"{n} {c:+.2f}" for n, c in zip(FEATURES, beta[1:])))


if __name__ == "__main__":
    main()
