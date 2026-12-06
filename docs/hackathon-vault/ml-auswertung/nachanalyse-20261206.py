#!/usr/bin/env python3
"""Post-hoc-Nachanalyse zum Serienvergleich vom 06.12.2026 (erklaerend, kein neues Testergebnis).

Aus dem Vault-Verzeichnis:
    python3 -B ml-auswertung/nachanalyse-20261206.py "$HOME/lidar-probe"

Nutzt Datenaufbereitung, Modelle und Alarmregel aus eval_supervised.py unveraendert.
"""

import argparse
import csv
import json
from math import comb
from pathlib import Path
import subprocess
import sys
import tempfile

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
import eval_supervised as ev  # noqa: E402

NAMES = ("peak_g", "std_g", "gx", "gy", "gz", "ext_med", "still_max", "geo_fehlt")
NO_ORIENTATION = [0, 1, 5, 6, 7]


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


def phase_windows(run):
    """Fenster komplett zwischen E und A (w[1] ist das Fensterende)."""
    return [w for w in run.windows if run.markers["E"] <= w[1] - 2 and w[1] <= run.markers["A"]]


def coefficients(train):
    """Standardisierte Koeffizienten, gleiche Anpassung wie ev.fit_logistic."""
    labeled = [w for run in train for w in run.windows if w[2] is not None]
    x = np.array([w[4] for w in labeled])
    y = np.array([w[2] for w in labeled])
    x = np.where(np.isnan(x), np.nanmedian(x, axis=0), x)
    scale = x.std(axis=0)
    scale[scale < 1e-12] = 1
    x = np.column_stack((np.ones(len(x)), (x - x.mean(axis=0)) / scale))
    weights = len(y) / (2 * np.bincount(y)[y])
    penalty = np.diag([0, *([1] * (x.shape[1] - 1))])
    beta = np.zeros(x.shape[1])
    for _ in range(50):
        prob = 1 / (1 + np.exp(-np.clip(x @ beta, -40, 40)))
        step = np.linalg.solve((x.T * (prob * (1 - prob) * weights)) @ x + penalty,
                               x.T @ ((prob - y) * weights) + penalty @ beta)
        beta -= step
        if np.linalg.norm(step) < 1e-8:
            break
    return beta[1:], len(y), int(y.sum())


def run_alarms(train, tests, columns):
    labeled = [w for run in train for w in run.windows if w[2] is not None]
    predict = ev.fit_logistic(np.array([w[4] for w in labeled]),
                              np.array([w[2] for w in labeled]), columns)
    return [(run.action, bool(ev.sustained(run.windows, predict(np.array([w[4] for w in run.windows])) >= 0.5)))
            for run in tests]


def count(results, positive):
    hits = [alarm for action, alarm in results if (action in ev.POSITIVE) == positive]
    return f"{sum(hits)}/{len(hits)}"


def threshold_counts(predictions, threshold):
    """Count runs with an event anywhere, during the marked phase, and in controls."""
    hits = in_phase = false_alarms = 0
    for run, scores in predictions:
        events = ev.sustained(run.windows, scores >= threshold)
        if run.action in ev.POSITIVE:
            hits += bool(events)
            in_phase += any(run.markers["E"] <= t <= run.markers["A"] for t in events)
        else:
            false_alarms += bool(events)
    return hits, in_phase, false_alarms


def run_predictions(runs, predict):
    return [(run, predict(np.array([window[4] for window in run.windows]))) for run in runs]


def relative_orientation(run, data):
    """Replace the three absolute axes with a cosine relative to recording start."""
    with (data / f"{run.stem}-wearable.csv").open(newline="") as stream:
        samples = list(csv.DictReader(stream))
    reference_end = float(samples[0]["t_monotonic_s"]) + 2.0
    if reference_end > run.windows[0][1] - 2:
        raise ValueError(f"{run.stem}: reference overlaps the first scored window")
    axes = np.array([
        [float(sample[f"a{axis}_m_s2"]) for axis in "xyz"]
        for sample in samples
        if float(sample["t_monotonic_s"]) < reference_end
        and sample["clipped"] == sample["overrun"] == "0"
    ])
    if len(axes) < 20 or not np.isfinite(axes).all():
        raise ValueError(f"{run.stem}: unusable orientation reference")
    direction = axes.mean(axis=0)
    norm = np.linalg.norm(direction)
    if norm < 1e-12:
        raise ValueError(f"{run.stem}: undefined reference direction")

    features = np.array([window[4] for window in run.windows])
    relative = np.clip(features[:, 2:5] @ (direction / norm), -1, 1)
    return np.column_stack((features[:, NO_ORIENTATION], relative))


def relative_predictions(train, test, features):
    labeled = [(row, window[2]) for run in train
               for row, window in zip(features[run.stem], run.windows)
               if window[2] is not None]
    x, y = zip(*labeled)
    predict = ev.fit_logistic(np.array(x), np.array(y), list(range(len(x[0]))))
    return [(run, predict(features[run.stem])) for run in test]


def clopper_pearson(k, n, alpha=0.05):
    def cdf(p, upto):
        return sum(comb(n, i) * p ** i * (1 - p) ** (n - i) for i in range(upto + 1))

    def solve(target, upto, increasing):
        lo, hi = 0.0, 1.0
        for _ in range(60):
            mid = (lo + hi) / 2
            if (cdf(mid, upto) > target) != increasing:
                hi = mid
            else:
                lo = mid
        return (lo + hi) / 2

    lower = 0.0 if k == 0 else solve(1 - alpha / 2, k - 1, True)
    upper = 1.0 if k == n else solve(alpha / 2, k, True)
    return lower, upper


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("data", nargs="?", type=Path, default=Path.home() / "lidar-probe")
    parser.add_argument("--export-model", type=Path, help="write the relative posture model as JSON")
    args = parser.parse_args()
    data = args.data.expanduser()
    runs = load_runs(data)
    berkan = [r for r in runs if r.person == "berkan" and r.action in ev.CORE]
    adem = [r for r in runs if r.person == "adem"]
    extras = [r for r in runs if r.action in ev.EXTRAS]

    print("1) Mittelwerte in der Phase E-A (Fenster komplett zwischen E und A)")
    for person, group in (("berkan", berkan), ("adem", adem)):
        for action in ev.CORE:
            values = [w[4] for r in group if r.action == action for w in phase_windows(r)]
            if not values:
                print(f"   {person:6s} {action:15s} keine vollstaendigen Fenster in E-A")
                continue
            v = np.array(values)
            print(f"   {person:6s} {action:15s} n={len(v):3d} gz={np.nanmean(v[:, 4]):+.2f} "
                  f"ext_med={np.nanmean(v[:, 5]):.2f} m std_g={np.nanmean(v[:, 1]):.3f}")

    beta, n, positives = coefficients(berkan)
    print(f"\n2) Koeffizienten, alle Berkan-Kernlaeufe ({n} Fenster, {positives} positiv), standardisiert:")
    print("   " + ", ".join(f"{name} {value:+.2f}" for name, value in zip(NAMES, beta)))

    print("\n3) Adem mit Modell aus allen Berkan-Kernlaeufen: Fenster mit Score >= 0,5")
    _, _, models = ev.fit(berkan)
    for run in adem:
        scores = models["logistic"](np.array([w[4] for w in run.windows]))
        hits = [(round(w[1] - 2 - run.markers["E"], 1), round(float(p), 2),
                 None if np.isnan(w[4][5]) else round(float(w[4][5]), 2), round(float(w[4][4]), 2))
                for w, p in zip(run.windows, scores) if p >= 0.5]
        print(f"   {run.action:15s} (Start rel. E in s, Score, ext_med, gz): {hits[:6]}{' ...' if len(hits) > 6 else ''}")

    chair = next(run for run in adem if run.action == "sitzen")
    chair_windows = phase_windows(chair)
    observed = np.array([window[4] for window in chair_windows])
    control = observed.copy()
    train_orientation = np.array([window[4][2:5] for run in berkan
                                  for window in run.windows if window[2] is not None]).mean(axis=0)
    control[:, 2:5] = train_orientation
    chair_model = models["logistic"]
    for label, scores in (("beobachtet", chair_model(observed)),
                          ("Lagemerkmale auf Trainingsmittel", chair_model(control))):
        events = ev.sustained(chair_windows, scores >= 0.5)
        print(f"   Adem Stuhlsitzen E-A, {label}: "
              f"Median {np.median(scores):.2f}, Bereich {scores.min():.2f}–{scores.max():.2f}, "
              f"Alarm {'ja' if events else 'nein'}")
    lie = next(run for run in adem if run.action == "liegen_seite")
    scores = chair_model(np.array([window[4] for window in lie.windows]))
    first = next(window for window, score in zip(lie.windows, scores) if score >= 0.5)
    relative_to_b = first[1] - 2 - lie.markers["B"]
    print(f"   Adem Seitenlage: Erstes Fenster über der Schwelle startet {relative_to_b:+.2f} s relativ zu B.")

    print("\n3b) Berkan, harmlose Kernlaeufe je zurueckgehaltener Runde: Fenster mit Score >= 0,5")
    berkan_predictions = []
    for rnd in (1, 2, 3):
        _, _, fold = ev.fit([r for r in berkan if r.group != rnd])
        berkan_predictions.extend(run_predictions([r for r in berkan if r.group == rnd],
                                                  fold["logistic"]))
        for run in (r for r in berkan if r.group == rnd and r.action not in ev.POSITIVE):
            scores = fold["logistic"](np.array([w[4] for w in run.windows]))
            hits = [(round(w[1] - 2 - run.markers["E"], 1), round(float(p), 2),
                     None if np.isnan(w[4][5]) else round(float(w[4][5]), 2), round(float(w[4][4]), 2))
                    for w, p in zip(run.windows, scores) if p >= 0.5]
            if hits:
                print(f"   Runde {rnd} {run.action:13s} (Start rel. E, Score, ext_med, gz): {hits}")

    print("\n4) POST HOC: Regression ohne Handgelenk-Lage (peak_g, std_g, ext_med, still_max, geo_fehlt)")
    folds = []
    for rnd in (1, 2, 3):
        folds += run_alarms([r for r in berkan if r.group != rnd], [r for r in berkan if r.group == rnd],
                            NO_ORIENTATION)
    held_out = run_alarms(berkan, adem, NO_ORIENTATION)
    extra = run_alarms(berkan, extras, NO_ORIENTATION)
    print(f"   Berkan Liegen {count(folds, True)}, Berkan harmlos {count(folds, False)}, "
          f"Zusatzlaeufe {count(extra, False)}, Adem Liegen {count(held_out, True)}, Adem harmlos {count(held_out, False)}")
    print("   harmlose Alarme Berkan:", sorted(a for a, alarm in folds if alarm and a not in ev.POSITIVE))

    print("\n5) 95-%-Intervalle (Clopper-Pearson) fuer die Hauptzahlen des kombinierten Modells")
    for label, k, n in (("Berkan Liegen erkannt", 6, 6), ("Berkan harmlose Kernlaeufe mit Alarm", 2, 9)):
        lo, hi = clopper_pearson(k, n)
        print(f"   {label} {k}/{n}: {lo:.0%} bis {hi:.0%}")


    print("\n6) POST HOC: Schwellenraster ohne Neutraining")
    print("   Pro Gruppe: Liegelauf mit Alarm / Beginn in E-A / Fehlalarme")
    adem_predictions = run_predictions(adem, models["logistic"])
    extra_predictions = run_predictions(extras, models["logistic"])
    for threshold in (0.50, 0.60, 0.80, 0.95, 0.98):
        b = threshold_counts(berkan_predictions, threshold)
        a = threshold_counts(adem_predictions, threshold)
        x = threshold_counts(extra_predictions, threshold)
        print(f"   {threshold:.2f} | Berkan {b} | Adem {a} | Zusatzlaeufe {x[2]}/3")


    print("\n7) POST HOC: Lage relativ zu den ersten zwei Wearable-Sekunden")
    features = {run.stem: relative_orientation(run, data) for run in runs}
    if args.export_model:
        labeled = [(row, window[2]) for run in berkan
                   for row, window in zip(features[run.stem], run.windows)
                   if window[2] is not None]
        x, y = zip(*labeled)
        parameters = ev.fit_logistic_parameters(np.array(x), np.array(y), list(range(len(x[0]))))
        model = dict(schema=1, features=["peak_g", "variation_g", "extent_median", "still_max",
                                         "geometry_missing", "relative_orientation"])
        model.update({k: vector.tolist() for k, vector in zip(("fill", "center", "scale", "beta"), parameters)})
        args.export_model.write_text(json.dumps(model, indent=2, allow_nan=False) + "\n")
    berkan_relative = []
    for rnd in (1, 2, 3):
        berkan_relative.extend(relative_predictions(
            [r for r in berkan if r.group != rnd],
            [r for r in berkan if r.group == rnd], features))
    groups = (("Berkan", berkan_relative),
              ("Adem", relative_predictions(berkan, adem, features)),
              ("Zusatzlaeufe", relative_predictions(berkan, extras, features)))
    print("   Pro Gruppe: Liegelauf mit Alarm / Beginn in E-A / Fehlalarme")
    for label, predictions in groups:
        print(f"   {label}: {threshold_counts(predictions, 0.50)}")


if __name__ == "__main__":
    main()
