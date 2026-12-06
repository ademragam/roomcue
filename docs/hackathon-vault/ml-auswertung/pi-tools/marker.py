#!/usr/bin/env python3
"""Marker fuer einen SilentGuard-Aufnahmelauf setzen, danach Qualitaetscheck.

Laeuft AUF DEM PI (gleiche time.monotonic()-Uhr wie LiDAR- und Wearable-Recorder).

    Terminal 1:  bash ~/lidar-probe/record-trial.sh m-liegen_ruecken-berkan
    Terminal 2:  python3 ~/lidar-probe/marker.py m-liegen_ruecken-berkan

Enter setzt der Reihe nach:
    B  Bewegung beginnt (Absenken, Buecken, Hinsetzen)
    E  Endposition erreicht (liegt, sitzt, Hand am Gegenstand)
    A  Aufstehen/Aufrichten beginnt
u + Enter nimmt den letzten Marker zurueck, q + Enter beendet ohne weitere Marker.
Danach wartet das Skript, bis der Recorder fertig ist, speichert <lauf>-markers.csv,
prueft den Lauf und haengt eine Zeile an ~/lidar-probe/protokoll.csv an.
"""

import argparse
import csv
from datetime import datetime
from pathlib import Path
import sys
import time

sys.path.insert(0, str(Path(__file__).resolve().parent))
from check_run import DATA, MARKER_ORDER, check  # noqa: E402

LABELS = {"B": "Bewegung beginnt", "E": "Endposition erreicht", "A": "Aufstehen beginnt"}


def collect():
    markers = []
    while len(markers) < len(MARKER_ORDER):
        kind = MARKER_ORDER[len(markers)]
        cmd = input(f"[Enter] = {kind} ({LABELS[kind]})   u = zurueck, q = fertig > ").strip().lower()
        now = time.monotonic()
        if cmd == "q":
            break
        if cmd == "u":
            if markers:
                print(f"   {markers.pop()[0]} entfernt")
            continue
        markers.append((kind, now))
        print(f"   {kind} gesetzt")
    return markers


def wait_for_run(data, label, since_wall, timeout_s=90, settle_s=3.0):
    """Neuesten Lauf mit diesem Label finden und warten, bis beide Dateien nicht mehr wachsen."""
    deadline = time.time() + timeout_s
    print("Warte auf Ende der Aufnahme ...", flush=True)
    while time.time() < deadline:
        candidates = [p for p in data.glob(f"{label}-*-wearable.csv") if p.stat().st_mtime >= since_wall - 2]
        if candidates:
            wear = max(candidates, key=lambda p: p.name)
            stem = wear.with_name(wear.name[: -len("-wearable.csv")])
            lidar = stem.with_name(stem.name + "-lidar.jsonl")
            if lidar.exists():
                newest = max(wear.stat().st_mtime, lidar.stat().st_mtime)
                if time.time() - newest >= settle_s:
                    return stem
        time.sleep(0.5)
    return None


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("label", help="gleiches Label wie bei record-trial.sh, z. B. m-liegen_ruecken-berkan")
    ap.add_argument("--data", type=Path, default=DATA)
    args = ap.parse_args()

    since_wall = time.time()
    try:
        markers = collect()
    except (KeyboardInterrupt, EOFError):
        print("\nAbgebrochen, keine Marker gespeichert.")
        return
    stem = wait_for_run(args.data, args.label, since_wall)
    if stem is None:
        stem = args.data / f"{args.label}-unpaired-{datetime.now():%Y%m%d-%H%M%S}"
        print(f"! Keine fertige Aufnahme mit Label {args.label} gefunden. Marker liegen in {stem.name}-markers.csv")
    with stem.with_name(stem.name + "-markers.csv").open("w", newline="") as f:
        w = csv.writer(f)
        w.writerow(("marker", "t_monotonic_s"))
        w.writerows((k, f"{t:.6f}") for k, t in markers)
    if "unpaired" in stem.name:
        return

    verdict, lines = check(stem)
    print("\n".join(lines))
    try:
        note = input("Notiz zum Lauf (Enter = keine) > ").strip()
    except (KeyboardInterrupt, EOFError):
        note = ""
    log = args.data / "protokoll.csv"
    new = not log.exists()
    with log.open("a", newline="") as f:
        w = csv.writer(f)
        if new:
            w.writerow(("lauf", "urteil", "notiz", "geprueft"))
        w.writerow((stem.name, verdict, note, f"{datetime.now():%H:%M:%S}"))
    if verdict == "WIEDERHOLEN":
        print(">>> Lauf wiederholen (gleiches Label). Der fehlerhafte Lauf bleibt als Datei liegen, "
              "steht aber im Protokoll als WIEDERHOLEN und wird in der Auswertung ignoriert.")


if __name__ == "__main__":
    main()
