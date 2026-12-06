#!/usr/bin/env python3
"""Qualitaetscheck fuer einen SilentGuard-Aufnahmelauf (LiDAR + Wearable + Marker).

Aufruf auf dem Pi oder ThinkPad:
    python3 check_run.py                      # neuester Lauf in ~/lidar-probe
    python3 check_run.py m-liegen_ruecken-berkan-20261205-231500
    python3 check_run.py --data ~/lidar-probe STEM ...

Nur Standardbibliothek. Zeiten in der Ausgabe relativ zum ersten Wearable-Sample.
"""

import argparse
import csv
import json
import math
from pathlib import Path
import sys

DATA = Path.home() / "lidar-probe"
MIN_RATE_HZ = 40.0
DROPOUT_S = 3.0          # eine Luecke darueber = WLAN-Aussetzer -> wiederholen
WINDOW_GAP_S = 0.25      # gleicher Filter wie in der Auswertung (2-s-Fenster, 1-s-Schritt)
MIN_CLEAN_SHARE = 0.5    # Anteil sauberer Fenster darunter -> wiederholen
WARN_CLEAN_SHARE = 0.8
MIN_CLEAN_LIE_WINDOWS = 4
MIN_OVERLAP_S = 30.0
# Aktionen, bei denen alle drei Marker Pflicht sind (Positivklasse "liegt am Boden").
MARKER_REQUIRED = ("liegen_ruecken", "liegen_seite", "matte")
MARKER_ORDER = ("B", "E", "A")


def action_of(stem_name):
    parts = stem_name.split("-")
    return parts[1] if len(parts) >= 5 and parts[0] == "m" else None


def newest_stem(data):
    pairs = sorted(data.glob("*-wearable.csv"), key=lambda p: p.stat().st_mtime)
    if not pairs:
        raise SystemExit(f"Keine Aufnahmen in {data}")
    return pairs[-1].with_name(pairs[-1].name[: -len("-wearable.csv")])


def clean_windows(times, start, end):
    """(Fensterstart, sauber?) fuer 2-s-Fenster mit 1-s-Schritt; sauber = keine Luecke > WINDOW_GAP_S."""
    out, t, i = [], start, 0
    while t + 2 <= end:
        while i < len(times) and times[i] < t:
            i += 1
        j, prev, ok = i, t, True
        while j < len(times) and times[j] < t + 2:
            ok &= times[j] - prev <= WINDOW_GAP_S
            prev = times[j]
            j += 1
        ok &= (t + 2) - prev <= WINDOW_GAP_S
        out.append((t, ok))
        t += 1
    return out


def load(stem):
    lidar_path = stem.with_name(stem.name + "-lidar.jsonl")
    wear_path = stem.with_name(stem.name + "-wearable.csv")
    marker_path = stem.with_name(stem.name + "-markers.csv")
    with lidar_path.open() as f:
        scans = [json.loads(line) for line in f if line.strip()]
    with wear_path.open(newline="") as f:
        rows = list(csv.DictReader(f))
    markers = []
    if marker_path.exists():
        with marker_path.open(newline="") as f:
            markers = [(r["marker"], float(r["t_monotonic_s"])) for r in csv.DictReader(f)]
    return scans, rows, markers


def check(stem):
    """Gibt (verdict, lines) zurueck. verdict ist 'OK', 'OK mit Hinweis' oder 'WIEDERHOLEN'."""
    scans, rows, markers = load(stem)
    problems, notes, lines = [], [], []
    if not rows or not scans:
        return "WIEDERHOLEN", [f"{stem.name}: leerer Stream (LiDAR {len(scans)}, Wearable {len(rows)})"]

    valid = []
    for r in rows:
        if r.get("clipped") == "0" and r.get("overrun") == "0":
            axes = [float(r[k]) for k in ("ax_m_s2", "ay_m_s2", "az_m_s2")]
            if all(map(math.isfinite, axes)):
                valid.append(float(r["t_monotonic_s"]))
    if len(valid) < 2:
        return "WIEDERHOLEN", [f"{stem.name}: kaum gueltige Wearable-Samples ({len(valid)})"]
    origin = valid[0]
    lt = [s["t_monotonic_s"] for s in scans]
    start, end = max(lt[0], valid[0]), min(lt[-1], valid[-1])
    overlap = end - start
    inside = [t for t in valid if start <= t <= end]
    rate = len(inside) / overlap if overlap > 0 else 0.0
    anchors = [start, *inside, end]
    gaps = sorted(((b - a, a - origin) for a, b in zip(anchors, anchors[1:])), reverse=True)
    max_gap = gaps[0][0] if gaps else float("inf")
    clean = clean_windows(inside, start, end)
    share = sum(ok for _, ok in clean) / len(clean) if clean else 0.0

    geo = [s for s in scans if s.get("cluster_extent_m") is not None]
    hints = [s["t_monotonic_s"] - origin for s in scans if s.get("lidar_hint")]
    max_ext = max((s["cluster_extent_m"] for s in geo), default=None)

    lines.append(f"Lauf {stem.name}")
    lines.append(f"  Ueberlappung {overlap:5.1f} s | Wearable {len(valid)} Zeilen, {rate:4.1f} Hz | "
                 f"groesste Luecke {max_gap:4.2f} s | saubere Fenster {sum(ok for _, ok in clean)}/{len(clean)}")
    if len(gaps) > 1:
        lines.append("  Top-Luecken: " + ", ".join(f"{g:.2f} s bei +{t:.1f} s" for g, t in gaps[:3]))
    lines.append(f"  LiDAR {len(scans)} Scans, {len(geo)} mit Geometrie, max. Ausdehnung "
                 f"{'-' if max_ext is None else f'{max_ext:.2f} m'}, Hinweis in {len(hints)} Scans"
                 + (f" (erster bei +{hints[0]:.1f} s)" if hints else ""))

    if overlap < MIN_OVERLAP_S:
        problems.append(f"Ueberlappung nur {overlap:.1f} s (< {MIN_OVERLAP_S:.0f} s)")
    if rate < MIN_RATE_HZ:
        problems.append(f"Wearable-Rate {rate:.1f} Hz (< {MIN_RATE_HZ:.0f} Hz)")
    if max_gap > DROPOUT_S:
        problems.append(f"WLAN-Aussetzer: Luecke {max_gap:.2f} s (> {DROPOUT_S:.0f} s)")
    if share < MIN_CLEAN_SHARE:
        problems.append(f"nur {share:.0%} saubere Fenster (< {MIN_CLEAN_SHARE:.0%})")
    elif share < WARN_CLEAN_SHARE:
        notes.append(f"nur {share:.0%} saubere Fenster, Hotspot/Abstand pruefen")

    action = action_of(stem.name)
    kinds = [k for k, _ in markers]
    if markers:
        lines.append("  Marker: " + ", ".join(f"{k} +{t - origin:.1f} s" for k, t in markers))
    if action in MARKER_REQUIRED and kinds != list(MARKER_ORDER):
        problems.append(f"Marker {kinds or 'fehlen'} statt B, E, A (Pflicht bei {action})")
    elif markers and kinds != list(MARKER_ORDER)[: len(kinds)]:
        problems.append(f"Marker-Reihenfolge {kinds} ungueltig")
    times = [t for _, t in markers]
    if times != sorted(times):
        problems.append("Marker zeitlich nicht aufsteigend")
    outside = [k for k, t in markers if not start <= t <= end]
    if outside:
        problems.append(f"Marker {outside} ausserhalb der Aufnahme (Recorder zu spaet/zu frueh?)")
    if action is None:
        notes.append("Label nicht im Schema m-<aktion>-<person>; Lauf wird in der Auswertung ignoriert")

    if action in MARKER_REQUIRED and kinds == list(MARKER_ORDER):
        e, a = times[1], times[2]
        lie = [s for s in scans if e <= s["t_monotonic_s"] <= a]
        lie_geo = [s["cluster_extent_m"] for s in lie if s.get("cluster_extent_m") is not None]
        lie_hint = sum(bool(s.get("lidar_hint")) for s in lie)
        lines.append(f"  Liegephase {a - e:4.1f} s: {len(lie_geo)}/{len(lie)} Scans mit Geometrie, "
                     f"Ausdehnung max {max(lie_geo) if lie_geo else float('nan'):.2f} m, Hinweis in {lie_hint} Scans")
        lie_clean = sum(ok for t, ok in clean if e <= t and t + 2 <= a)
        lines.append(f"  saubere Fenster komplett in der Liegephase: {lie_clean}")
        if lie_clean < MIN_CLEAN_LIE_WINDOWS:
            problems.append(f"nur {lie_clean} saubere Fenster in der Liegephase (< {MIN_CLEAN_LIE_WINDOWS})")
        if a - e < 6:
            problems.append(f"Liegephase nur {a - e:.1f} s (Ziel ca. 10 s)")
        if not lie_hint:
            notes.append("LiDAR-Hinweis blieb in der Liegephase aus. Das ist ein echter Befund, "
                         "NICHT wiederholen, solange Sensoren und Marker ok sind")

    verdict = "WIEDERHOLEN" if problems else ("OK mit Hinweis" if notes else "OK")
    lines += [f"  ! {p}" for p in problems] + [f"  i {n}" for n in notes]
    lines.append(f"  => {verdict}")
    return verdict, lines


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("stems", nargs="*", help="Lauf-Stems ohne Endung; leer = neuester Lauf")
    ap.add_argument("--data", type=Path, default=DATA)
    args = ap.parse_args()
    stems = [args.data / s for s in args.stems] or [newest_stem(args.data)]
    worst = 0
    for stem in stems:
        verdict, lines = check(stem)
        print("\n".join(lines))
        worst = max(worst, verdict == "WIEDERHOLEN")
    sys.exit(worst)


if __name__ == "__main__":
    main()
