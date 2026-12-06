#!/usr/bin/env python3
"""Stress tests for the marked-series comparison (06.12.2026). Checks only, no tuning.

1. Exact permutation test: is the combined model better than chance at run level?
   Within each of Berkan's three rounds, two of the five runs are declared "lying"
   in every possible way (10^3 = 1000 assignments, the true one included). For each
   assignment the full held-out-round evaluation is repeated with the pseudo labels.
   Statistic: detection rate minus false-alarm rate at run level.
2. Sensitivity: the pre-registered rule (score >= 0.5 in 3 windows in a row, L2 = 1)
   next to nearby settings. The pre-registered row stays the reported result.
3. Reverse transfer: trained on Adem's five runs, tested on Berkan's runs.

    python3 -B ml-auswertung/stresstest-20261206.py "$HOME/lidar-probe"
"""

from itertools import combinations, product
from pathlib import Path
import sys

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
import eval_supervised as ev  # noqa: E402
from export_model import load_runs  # noqa: E402


def fit(x, y, penalty=1.0):
    """ev.fit_logistic with a configurable L2 strength; returns a predict function."""
    if y.sum() == 0:
        return lambda values: np.zeros(len(values))
    fill = np.nanmedian(x, axis=0)
    x = np.where(np.isnan(x), fill, x)
    center, scale = x.mean(axis=0), x.std(axis=0)
    scale[scale < 1e-12] = 1
    design = np.column_stack((np.ones(len(x)), (x - center) / scale))
    weights = len(y) / (2 * np.bincount(y, minlength=2)[y])
    reg = np.diag([0, *([penalty] * (design.shape[1] - 1))])
    beta = np.zeros(design.shape[1])
    for _ in range(50):
        prob = 1 / (1 + np.exp(-np.clip(design @ beta, -40, 40)))
        step = np.linalg.solve((design.T * (prob * (1 - prob) * weights)) @ design + reg,
                               design.T @ ((prob - y) * weights) + reg @ beta)
        beta -= step
        if np.linalg.norm(step) < 1e-8:
            break

    def predict(values):
        values = np.where(np.isnan(values), fill, values)
        return 1 / (1 + np.exp(-np.clip(beta[0] + ((values - center) / scale) @ beta[1:], -40, 40)))
    return predict


def label(run, positive):
    """Same rule as ev.label_window, applied to a possibly pseudo-positive run."""
    if not positive:
        return [0] * len(run.windows)
    b_, e_, a_ = run.markers["B"], run.markers["E"], run.markers["A"]
    out = []
    for _, end, *_ in run.windows:
        start = end - 2
        out.append(1 if e_ <= start and end <= a_ else 0 if end <= b_ or start >= a_ + 3 else None)
    return out


def training_set(runs, positives):
    xs, ys = [], []
    for run in runs:
        for w, lab in zip(run.windows, label(run, run.stem in positives)):
            if lab is not None:
                xs.append(w[4])
                ys.append(lab)
    return np.array(xs), np.array(ys, dtype=int)


def alarms(run, predict, threshold=0.5, consecutive=3):
    flags = predict(np.array([w[4] for w in run.windows])) >= threshold
    count, previous = 0, None
    for (index, *_), flag in zip(run.windows, flags):
        count = (count + 1 if previous == index - 1 else 1) if flag else 0
        previous = index
        if count == consecutive:
            return True
    return False


def held_out_rounds(berkan, positives, threshold=0.5, consecutive=3, penalty=1.0):
    result = {}
    for rnd in (1, 2, 3):
        x, y = training_set([r for r in berkan if r.group != rnd], positives)
        predict = fit(x, y, penalty)
        for run in (r for r in berkan if r.group == rnd):
            result[run.stem] = alarms(run, predict, threshold, consecutive)
    return result


def rates(result, positives):
    pos = [v for k, v in result.items() if k in positives]
    neg = [v for k, v in result.items() if k not in positives]
    return sum(pos), len(pos), sum(neg), len(neg)


def main():
    data = Path(sys.argv[1]).expanduser() if len(sys.argv) > 1 else Path.home() / "lidar-probe"
    runs = load_runs(data)
    berkan = [r for r in runs if r.person == "berkan" and r.action in ev.CORE]
    adem = [r for r in runs if r.person == "adem"]
    extras = [r for r in runs if r.person == "berkan" and r.action in ev.EXTRAS]
    truth = {r.stem for r in berkan + adem if r.action in ev.POSITIVE}

    print("1) Exact permutation test (within-round label assignments, held-out rounds)")
    tp, p, fp, n = rates(held_out_rounds(berkan, truth), {r.stem for r in berkan} & truth)
    observed = tp / p - fp / n
    print(f"   observed: lying {tp}/{p}, false alarms {fp}/{n}, statistic {observed:.3f}")
    per_round = [[r.stem for r in berkan if r.group == rnd] for rnd in (1, 2, 3)]
    stats = []
    for choice in product(*(combinations(stems, 2) for stems in per_round)):
        pseudo = {stem for pair in choice for stem in pair}
        tp_, p_, fp_, n_ = rates(held_out_rounds(berkan, pseudo), pseudo)
        stats.append(tp_ / p_ - fp_ / n_)
    stats = np.array(stats)
    print(f"   assignments: {len(stats)}; at least as good as observed: {(stats >= observed - 1e-12).sum()} "
          f"-> exact p = {(stats >= observed - 1e-12).mean():.3f}")
    print(f"   median statistic under random labels: {np.median(stats):.3f}, 95th percentile "
          f"{np.percentile(stats, 95):.3f}")

    print("\n2) Sensitivity (Berkan held-out rounds | Adem with model from all Berkan core runs)")
    print("   threshold  windows  L2    Berkan lying  Berkan false  Adem lying  Adem false")
    for threshold, consecutive, penalty in product((0.4, 0.5, 0.6), (2, 3, 4), (0.1, 1.0, 10.0)):
        b = rates(held_out_rounds(berkan, truth, threshold, consecutive, penalty), truth)
        x, y = training_set(berkan, truth)
        predict = fit(x, y, penalty)
        a = rates({r.stem: alarms(r, predict, threshold, consecutive) for r in adem}, truth)
        mark = "  <- pre-registered" if (threshold, consecutive, penalty) == (0.5, 3, 1.0) else ""
        print(f"   {threshold:9.1f}  {consecutive:7d}  {penalty:4g}  {b[0]}/{b[1]:<11} {b[2]}/{b[3]:<11} "
              f"{a[0]}/{a[1]:<9} {a[2]}/{a[3]}{mark}")

    print("\n3) Reverse transfer: trained on Adem's 5 runs, tested on Berkan")
    x, y = training_set(adem, truth)
    predict = fit(x, y)
    core = rates({r.stem: alarms(r, predict) for r in berkan}, truth)
    extra = sum(alarms(r, predict) for r in extras)
    print(f"   Berkan core: lying {core[0]}/{core[1]}, false alarms {core[2]}/{core[3]}; "
          f"extra runs with alarm {extra}/{len(extras)}")
    for run in berkan + extras:
        if alarms(run, predict) != (run.stem in truth):
            print(f"   {'missed' if run.stem in truth else 'false alarm'}: {run.action} (round {run.group})")


if __name__ == "__main__":
    main()
