#!/usr/bin/env python3
"""Long-lie rule check (06.12.2026): how long does the score stay above 0.5 without a break?

    python3 -B ml-auswertung/langlieger-20261206.py "$HOME/lidar-probe" ~/thermalguard-ml-score/pi/models/silentguard-logreg-20261206.json

1. Held-out rounds (Berkan) and Adem: longest unbroken run of windows >= 0.5 per run,
   and the seconds between "on floor" (3rd window) and the end of that run.
2. "Bed" proxy: Berkan's lying windows scored by the final model with the LiDAR
   geometry removed (no cluster in the floor area), versus with geometry.
"""
import json
from pathlib import Path
import sys

import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import eval_supervised as ev  # noqa: E402
from export_model import load_runs  # noqa: E402
import importlib.util  # noqa: E402
spec = importlib.util.spec_from_file_location("st", HERE / "stresstest-20261206.py")
st = importlib.util.module_from_spec(spec); spec.loader.exec_module(st)


def longest(run, probs, threshold=0.5):
    best, cur, prev = 0, 0, None
    for (index, *_), p in zip(run.windows, probs):
        cur = (cur + 1 if prev == index - 1 else 1) if p >= threshold else 0
        prev = index
        best = max(best, cur)
    return best


def main():
    data = Path(sys.argv[1]).expanduser()
    runs = load_runs(data)
    berkan = [r for r in runs if r.person == "berkan" and r.action in ev.CORE]
    extras = [r for r in runs if r.person == "berkan" and r.action in ev.EXTRAS]
    adem = [r for r in runs if r.person == "adem"]
    truth = {r.stem for r in runs if r.action in ev.POSITIVE}
    rows = []
    for rnd in (1, 2, 3):
        x, y = st.training_set([r for r in berkan if r.group != rnd], truth)
        predict = st.fit(x, y)
        for run in [r for r in berkan + extras if r.group == rnd]:
            rows.append(("Berkan R%d" % rnd, run, longest(run, predict(np.array([w[4] for w in run.windows])))))
    x, y = st.training_set(berkan, truth)
    predict = st.fit(x, y)
    for run in adem:
        rows.append(("Adem", run, longest(run, predict(np.array([w[4] for w in run.windows])))))
    print("Longest unbroken run of windows >= 0.5 (1 window = 1 s). 'on floor' needs 3; "
          "a long-lie alarm after N s needs 3 + N.")
    for who, run, n in sorted(rows, key=lambda r: (r[1].action, r[0])):
        lie = ""
        if run.action in ev.POSITIVE:
            lie = f"  (lying E->A {run.markers['A'] - run.markers['E']:.1f} s)"
        print(f"  {who:10} {run.action:15} longest {n:2d} -> on floor for {max(0, n - 3):2d} s{lie}")
    for label, sel in (("harmless (core + extras)", lambda r: r.action not in ev.POSITIVE),
                       ("lying", lambda r: r.action in ev.POSITIVE)):
        group = [(w, r, n) for w, r, n in rows if sel(r)]
        for secs in (0, 5, 10, 15):
            hits = sum(n >= 3 + secs for _, _, n in group)
            print(f"  {label:25} alarm after {secs:2d} s on floor: {hits}/{len(group)}")

    spec_ = json.loads(Path(sys.argv[2]).read_text())
    feats = spec_["features"]
    fill, center, scale = map(np.array, (spec_["fill"], spec_["center"], spec_["scale"]))
    coef, b0 = np.array(spec_["coef"]), spec_["intercept"]
    prob = lambda X: 1 / (1 + np.exp(-np.clip(b0 + ((np.where(np.isnan(X), fill, X) - center) / scale) @ coef, -40, 40)))
    lie_windows = []
    for run in berkan + adem:
        if run.action not in ev.POSITIVE:
            continue
        e_, a_ = run.markers["E"], run.markers["A"]
        lie_windows += [np.array(w[4], float) for w in run.windows if e_ <= w[1] - 2 and w[1] <= a_]
    X = np.array(lie_windows)
    nogeo = X.copy()
    for name in feats:
        if "extent" in name or "still" in name:
            nogeo[:, feats.index(name)] = np.nan
        if "missing" in name or "geometry" in name:
            nogeo[:, feats.index(name)] = 1.0
    print("\nFinal model, lying windows (Berkan + Adem):", len(X))
    print(f"  with LiDAR geometry:        {np.mean(prob(X) >= 0.5):.0%} of windows >= 0.5, median {np.median(prob(X)):.2f}")
    print(f"  geometry removed ('bed'):   {np.mean(prob(nogeo) >= 0.5):.0%} of windows >= 0.5, median {np.median(prob(nogeo)):.2f}")
    print("  features:", feats)
    print("  coefficients:", [round(c, 2) for c in coef])


if __name__ == "__main__" and "--live" not in sys.argv:
    main()


# --- 3. The implemented long-lie rule, run through the live code on held-out rounds -------------
# python3 -B ml-auswertung/langlieger-20261206.py DATA MODEL.json --live ~/thermalguard-ml-score/pi

def live_long_lie(data, pi_dir, final_spec_path):
    import copy, csv, heapq
    from export_model import fit
    runs = load_runs(data)
    for name in ("live_fusion", "fusion", "record_wearable", "dashboard", "ml_score", "gpio_alarm"):
        sys.modules.pop(name, None)
    sys.path.insert(0, str(Path(pi_dir).expanduser().resolve()))
    import live_fusion, ml_score
    base = json.loads(Path(final_spec_path).read_text())

    def model_from(train):
        lab = [w for r in train for w in r.windows if w[2] is not None]
        fill, center, scale, beta = fit(np.array([w[4] for w in lab]), np.array([w[2] for w in lab]))
        spec_ = copy.deepcopy(base)
        spec_.update(fill=fill.tolist(), center=center.tolist(), scale=scale.tolist(),
                     intercept=float(beta[0]), coef=beta[1:].tolist(), name="held-out")
        return ml_score.MlModel(spec_)

    def replay(model, run, alarm_after):
        scorer = ml_score.MlScorer(model, alarm_after=alarm_after)
        inputs = live_fusion.LiveInputs(scorer)
        with (data / f"{run.stem}-wearable.csv").open(newline="") as f:
            rows = list(csv.DictReader(f))
        with (data / f"{run.stem}-lidar.jsonl").open() as f:
            lines = [l for l in f if l.strip()]
        keys = ("t_ms", "ax_m_s2", "ay_m_s2", "az_m_s2", "clipped", "overrun")
        merged = heapq.merge(((float(r["t_monotonic_s"]), 0, r) for r in rows),
                             ((json.loads(l)["t_monotonic_s"], 1, l) for l in lines), key=lambda e: e[:2])
        longest, last = 0.0, None
        for t, stream, payload in merged:
            if stream == 0:
                inputs.wearable(",".join(payload[k] for k in keys).encode(), ("rec", 5005), t)
            else:
                inputs.lidar(payload, t)
            scorer.tick(t)
            if scorer.floor_since is not None and scorer.last:
                longest = max(longest, scorer.last["window_end"] - scorer.floor_since)
            last = t
        scorer.tick(last + 10)
        return scorer.long_lie_events, longest

    berkan = [r for r in runs if r.person == "berkan" and r.action in ev.CORE]
    extras = [r for r in runs if r.person == "berkan" and r.action in ev.EXTRAS]
    adem = [r for r in runs if r.person == "adem"]
    plan = [(rnd, [r for r in berkan if r.group != rnd], [r for r in berkan + extras if r.group == rnd])
            for rnd in (1, 2, 3)] + [("Adem", berkan, adem)]
    print("\n3) Implemented long-lie rule (live code, held-out models): longest floor episode per run")
    totals = {}
    for rnd, train, test in plan:
        model = model_from(train)
        for run in test:
            res = {n: replay(model, run, n) for n in (10.0, 15.0)}
            longest = res[10.0][1]
            pos = run.action in ev.POSITIVE
            for n, (events, _) in res.items():
                key = ("lying" if pos else "harmless", n)
                hit = bool(events)
                totals[key] = (totals.get(key, (0, 0))[0] + hit, totals.get(key, (0, 0))[1] + 1)
            lie = f" (lying E->A {run.markers['A'] - run.markers['E']:.1f} s)" if pos else ""
            print(f"  {str(rnd):5} {run.action:15} longest on floor {longest:5.1f} s"
                  f"  alarm@10s {'JA' if res[10.0][0] else '-':2}  alarm@15s {'JA' if res[15.0][0] else '-'}{lie}")
    for (kind, n), (hits, total) in sorted(totals.items()):
        print(f"  {kind:9} alarm after {n:4.0f} s: {hits}/{total}")


if __name__ == "__main__" and "--live" in sys.argv:
    live_long_lie(Path(sys.argv[1]).expanduser(), sys.argv[sys.argv.index("--live") + 1], sys.argv[2])
