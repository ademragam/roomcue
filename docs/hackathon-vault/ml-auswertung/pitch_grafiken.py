#!/usr/bin/env python3
"""Two static SVG figures for the pitch (light theme, 1200 px wide).

    python3 -B ml-auswertung/pitch_grafiken.py "$HOME/lidar-probe"

1. zeitverlauf-seitenlage.svg: one held-out side-lying run of Berkan, LiDAR extent,
   wrist orientation and the score of the model trained WITHOUT this run.
2. vergleich-verfahren.svg: lying runs detected and harmless runs with an alarm,
   Berkan's held-out rounds, from serienvergleich-20261206.csv.
"""

import csv
from html import escape
import json
from pathlib import Path
import sys

import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import eval_supervised as ev  # noqa: E402
from export_model import load_runs  # noqa: E402

RUN = "m-liegen_seite-berkan-20261206-001940"
INK, INK2, GRID, AXIS, SURFACE = "#191919", "#666666", "#e7e7e7", "#c2c2c2", "#ffffff"
SERIES, MUTED, CRITICAL = "#257de0", "#8c8c8c", "#dc3c3d"
FONT = 'font-family="system-ui, -apple-system, Segoe UI, sans-serif"'


def text(x, y, s, size=14, fill=INK2, anchor="start", weight=400):
    return (f'<text x="{x:.1f}" y="{y:.1f}" {FONT} font-size="{size}" fill="{fill}" '
            f'text-anchor="{anchor}" font-weight="{weight}">{escape(s)}</text>')


def de(v, digits=1):
    return f"{v:.{digits}f}".replace(".", ",")


def timeline(runs, out):
    berkan = [r for r in runs if r.person == "berkan" and r.action in ev.CORE]
    run = next(r for r in berkan if r.stem == RUN)
    _, _, models = ev.fit([r for r in berkan if r.group != run.group])
    p = models["logistic"](np.array([w[4] for w in run.windows]))
    events = ev.sustained(run.windows, p >= 0.5)
    e = run.markers["E"]
    marks = {"B": run.markers["B"] - e, "E": 0.0, "A": run.markers["A"] - e}
    with (Path.home() / "lidar-probe" / f"{RUN}-lidar.jsonl").open() as f:
        scans = [json.loads(line) for line in f if line.strip()]
    extent = [(s["t_monotonic_s"] - e, s["cluster_extent_m"]) for s in scans]
    windows = [(w[1] - e, w[4][4], prob) for w, prob in zip(run.windows, p)]
    t0 = min(t for t, _ in extent)
    t1 = max(t for t, _ in extent)

    W, H = 1200, 760
    left, right = 110, 1160
    sx = lambda t: left + (t - t0) / (t1 - t0) * (right - left)
    panels = [  # title, y-range, ticks, reference line, top, height
        ("LiDAR: Ausdehnung des Clusters (m)", (0, 1.4), [0, 0.6, 1.2], (0.6, "Schwelle LiDAR-Hinweis 0,60 m")),
        ("Handgelenk: Lage gz (Richtung der Schwerkraft)", (-1.1, 1.1), [-1, 0, 1], None),
        ("KI-Score (Modell ohne diesen Lauf)", (0, 1.0), [0, 0.5, 1], (0.5, "Schwelle 0,5")),
    ]
    tops, height = [150, 345, 540], 145
    parts = [f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}">',
             f'<rect width="{W}" height="{H}" fill="{SURFACE}"/>',
             text(40, 48, "Gekrümmte Seitenlage: Regel und LiDAR schweigen, das Modell erkennt sie",
                  24, INK, weight=700),
             text(40, 80, "Berkan, zurückgehaltene Runde 2. Zeit relativ zu Marker E (Person liegt). "
                  "Live-Regel (3 g + LiDAR): kein Alarm. LiDAR-Hinweis: kein Alarm.", 16, INK2)]
    for (title, (lo, hi), ticks, ref), top in zip(panels, tops):
        sy = lambda v, lo=lo, hi=hi, top=top: top + height - (v - lo) / (hi - lo) * height
        parts.append(text(left, top - 12, title, 15, INK, weight=650))
        for tick in ticks:
            parts.append(f'<line x1="{left}" x2="{right}" y1="{sy(tick):.1f}" y2="{sy(tick):.1f}" '
                         f'stroke="{GRID}" stroke-width="1"/>')
            parts.append(text(left - 10, sy(tick) + 5, de(tick, 1 if tick % 1 else 0), 13, INK2, "end"))
        for name, t in marks.items():
            parts.append(f'<line x1="{sx(t):.1f}" x2="{sx(t):.1f}" y1="{top}" y2="{top + height}" '
                         f'stroke="{AXIS}" stroke-width="1.5" stroke-dasharray="4 4"/>')
        if ref:
            parts.append(f'<line x1="{left}" x2="{right}" y1="{sy(ref[0]):.1f}" y2="{sy(ref[0]):.1f}" '
                         f'stroke="{INK2}" stroke-width="1.5" stroke-dasharray="7 5"/>')
            parts.append(text(right, sy(ref[0]) - 7, ref[1], 13, INK2, "end"))
        if top == tops[0]:
            for (name, label), dy in zip((("B", "B: Absenken beginnt"), ("E", "E: liegt"), ("A", "A: Aufstehen")),
                                         (16, 34, 16)):
                parts.append(text(sx(marks[name]) + 6, top + dy, label, 13, INK2))
            segs, cur = [], []
            for t, v in extent:
                if v is None:
                    if cur:
                        segs.append(cur)
                    cur = []
                else:
                    cur.append(f"{sx(t):.1f},{sy(v):.1f}")
            if cur:
                segs.append(cur)
            for seg in segs:
                parts.append(f'<polyline points="{" ".join(seg)}" fill="none" stroke="{SERIES}" '
                             f'stroke-width="2" stroke-linejoin="round"/>')
        elif top == tops[1]:
            pts = " ".join(f"{sx(t):.1f},{sy(v):.1f}" for t, v, _ in windows)
            parts.append(f'<polyline points="{pts}" fill="none" stroke="{SERIES}" stroke-width="2" '
                         f'stroke-linejoin="round"/>')
            parts.append(text(sx(6), sy(-0.93) - 10, "Handgelenk umgedreht", 13, INK2))
        else:
            pts = " ".join(f"{sx(t):.1f},{sy(v):.1f}" for t, _, v in windows)
            parts.append(f'<polyline points="{pts}" fill="none" stroke="{SERIES}" stroke-width="2" '
                         f'stroke-linejoin="round"/>')
            for t, _, v in windows:
                parts.append(f'<circle cx="{sx(t):.1f}" cy="{sy(v):.1f}" r="3" fill="{SERIES}"/>')
            for t in events:
                t -= e
                parts.append(f'<circle cx="{sx(t):.1f}" cy="{sy(1.0):.1f}" r="8" fill="{CRITICAL}" '
                             f'stroke="{SURFACE}" stroke-width="2"/>')
                parts.append(text(sx(t) + 14, top - 12,
                                  f"! KI-Alarm: 3 Fenster ≥ 0,5, +{de(t)} s nach E", 14, INK, weight=650))
    axis_y = tops[-1] + height
    parts.append(f'<line x1="{left}" x2="{right}" y1="{axis_y}" y2="{axis_y}" stroke="{AXIS}" stroke-width="1"/>')
    for tick in range(int(np.ceil(t0 / 5) * 5), int(t1) + 1, 5):
        parts.append(text(sx(tick), axis_y + 22, (f"{tick:+d} s" if tick else "0 s").replace("-", "−"),
                          13, INK2, "middle"))
    parts.append(text(40, H - 20, "Fenster 2 s, Schritt 1 s, Punkt = Fensterende. Kontrolliertes Hinlegen, "
                      "kein echter Sturz. Eine Person, ein Raum.", 13, INK2))
    parts.append("</svg>")
    out.write_text("\n".join(parts))


def comparison(out):
    with (HERE / "serienvergleich-20261206.csv").open(newline="") as f:
        rows = [r for r in csv.DictReader(f) if r["split"].startswith("berkan_r")]
    methods = [("live_rule", "Live-Regel (3 g + LiDAR)"), ("lidar_hint", "LiDAR-Hinweis allein"),
               ("z_score", "z-Score (Anomalie)"), ("logistic_lidar", "Modell, nur LiDAR"),
               ("logistic_wearable", "Modell, nur Wearable"), ("logistic", "Modell, beide Sensoren")]
    stats = {}
    for key, _ in methods:
        mine = [r for r in rows if r["method"] == key]
        pos = [r for r in mine if r["action"].startswith("liegen")]
        neg = [r for r in mine if not r["action"].startswith("liegen")]
        stats[key] = (sum(int(r["alarm_in_run"]) for r in pos), len(pos),
                      sum(int(r["alarm_in_run"]) for r in neg), len(neg))
    W, H = 1200, 600
    label_x, row_h, top = 40, 56, 175
    panels = [(330, 690, 0, "Liegephasen erkannt", "höher ist besser"),
              (770, 1130, 2, "Fehlalarm in harmlosen Läufen", "niedriger ist besser")]
    parts = [f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}">',
             f'<rect width="{W}" height="{H}" fill="{SURFACE}"/>',
             text(40, 48, "Beide Sensoren zusammen: alle Liegephasen erkannt, ein Drittel der Fehlalarme",
                  24, INK, weight=700),
             text(40, 80, "Berkan, je eine Runde zurückgehalten: 6 Liegeläufe (3× Rücken, 3× Seite) und "
                  "9 harmlose Läufe (je 3× Aufheben, Bodensitzen, Stuhlsitzen)", 16, INK2)]
    for x0, x1, idx, title, hint in panels:
        total = stats["logistic"][idx + 1]
        parts.append(text(x0, top - 45, f"{title} (von {total})", 16, INK, weight=650))
        parts.append(text(x0, top - 24, hint, 13, INK2))
        sx = lambda v, x0=x0, x1=x1, total=total: x0 + v / total * (x1 - x0)
        for tick in range(0, total + 1, 3):
            parts.append(f'<line x1="{sx(tick):.1f}" x2="{sx(tick):.1f}" y1="{top - 8}" '
                         f'y2="{top + row_h * len(methods)}" stroke="{GRID}" stroke-width="1"/>')
            parts.append(text(sx(tick), top + row_h * len(methods) + 20, str(tick), 13, INK2, "middle"))
        parts.append(f'<line x1="{x0}" x2="{x0}" y1="{top - 8}" y2="{top + row_h * len(methods)}" '
                     f'stroke="{AXIS}" stroke-width="1.5"/>')
        for i, (key, _) in enumerate(methods):
            value, n = stats[key][idx], stats[key][idx + 1]
            y = top + i * row_h + (row_h - 24) / 2
            color = SERIES if key == "logistic" else MUTED
            width = sx(value) - x0
            if width > 0:
                r = min(4, width)
                parts.append(f'<path d="M{x0},{y:.1f} h{width - r:.1f} q{r},0 {r},{r} v{24 - 2 * r} '
                             f'q0,{r} -{r},{r} h-{width - r:.1f} z" fill="{color}"/>')
            parts.append(text(sx(value) + 8, y + 17, f"{value}/{n}", 15, INK,
                              weight=700 if key == "logistic" else 400))
    for i, (key, name) in enumerate(methods):
        y = top + i * row_h + row_h / 2 + 5
        parts.append(text(label_x, y, name, 16, INK, weight=700 if key == "logistic" else 400))
    parts.append(text(40, H - 20, "Alarm irgendwo im Lauf, Regeln vor der Aufnahme festgelegt. "
                      "Kleine Stichprobe: 6/6 entspricht einem 95-%-Intervall von 54–100 %.", 13, INK2))
    parts.append("</svg>")
    out.write_text("\n".join(parts))


def main():
    data = Path(sys.argv[1]).expanduser() if len(sys.argv) > 1 else Path.home() / "lidar-probe"
    target = HERE / "grafiken"
    target.mkdir(exist_ok=True)
    timeline(load_runs(data), target / "zeitverlauf-seitenlage.svg")
    comparison(target / "vergleich-verfahren.svg")
    print("written:", *sorted(p.name for p in target.glob("*.svg")))


if __name__ == "__main__":
    main()
