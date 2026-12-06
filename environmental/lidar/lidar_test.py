"""Lidar-Test fuer den Entscheidungspunkt Samstagmittag.

  python lidar/lidar_test.py info                 # Lidar erreichbar? Modell, Health
  python lidar/lidar_test.py scan-room            # leeren Raum scannen -> room_map.npz
  python lidar/lidar_test.py live                 # Live-Ansicht: Person als Abweichung
  python lidar/lidar_test.py live --no-plot       # nur Konsole (z. B. per SSH auf dem Pi)
  python lidar/lidar_test.py record --label gehen # Rohdaten als CSV fuers ML

Ohne Hardware: --sim anhaengen (simulierter Raum mit Person, die hinfaellt).
"""
import argparse
import csv
import itertools
import json
import math
import os
import sys
import tempfile
import time
from collections import deque
from pathlib import Path

import numpy as np

from roommap import RoomMap, cluster, polar_to_xy

HERE = os.path.dirname(os.path.abspath(__file__))
WINDOW_S = 1.5          # Glaettungsfenster (s)
LONG_CLUSTER_EXTENT_M = 0.8


def open_lidar(args, person=True):
    if args.sim:
        from sim import SimLidar
        return SimLidar(person=person)
    from rplidar_c1 import RPLidarC1
    try:
        return RPLidarC1(args.port, baudrate=args.baud)
    except Exception as e:
        sys.exit(f"Lidar an {args.port} nicht erreichbar: {e}\n"
                 "Tipps: ls /dev/ttyUSB*; Rechte: sudo usermod -aG dialout $USER (neu einloggen)")


def cmd_info(args):
    lidar = open_lidar(args)
    try:
        print("Info:  ", lidar.info())
        print("Health:", lidar.health())
        for i, (a, d, q) in enumerate(itertools.islice(lidar.iter_scans(), 5)):
            valid = d > 0
            print(f"Umdrehung {i}: {len(a)} Punkte, {valid.mean():.0%} gueltig, "
                  f"Distanz {d[valid].min():.2f}-{d[valid].max():.2f} m")
    finally:
        lidar.close()


def cmd_scan_room(args):
    print(f"Raum leer lassen! Scanne {args.rotations} Umdrehungen ...")
    lidar = open_lidar(args, person=False)
    try:
        scans = list(itertools.islice(lidar.iter_scans(), args.rotations))
    finally:
        lidar.close()
    room = RoomMap.from_scans(scans)
    room.save(args.map)
    print(f"Raumkarte gespeichert: {args.map} (Abdeckung {room.coverage():.0%} der Winkel)")


def load_area(path):
    with path.open(encoding="utf-8") as file:
        bounds = json.load(file)
    if not isinstance(bounds, dict):
        raise ValueError("JSON-Objekt mit xmin, xmax, ymin, ymax erwartet")
    values = [bounds[key] for key in ("xmin", "xmax", "ymin", "ymax")]
    if not all(type(value) in (int, float) and math.isfinite(value) for value in values):
        raise ValueError("Grenzen muessen endliche Zahlen in Metern sein")
    xmin, xmax, ymin, ymax = values
    if xmin >= xmax or ymin >= ymax:
        raise ValueError("Minimum muss kleiner als Maximum sein")
    return (xmin, ymin), (xmax, ymax)


def save_area(path, area):
    (xmin, ymin), (xmax, ymax) = area
    bounds = {"xmin": xmin, "xmax": xmax, "ymin": ymin, "ymax": ymax}
    temporary_path = None
    try:
        with tempfile.NamedTemporaryFile(mode="w", encoding="utf-8", dir=path.parent,
                                         delete=False) as file:
            temporary_path = Path(file.name)
            json.dump(bounds, file, indent=2, allow_nan=False)
            file.write("\n")
        temporary_path.replace(path)
    finally:
        if temporary_path is not None:
            temporary_path.unlink(missing_ok=True)


def cmd_live(args):
    if not os.path.exists(args.map):
        sys.exit(f"Keine Raumkarte {args.map}. Erst: scan-room")
    room = RoomMap.load(args.map, margin_m=args.margin, min_range_m=args.min_range)
    bg_xy = polar_to_xy(np.arange(len(room.background)) * 360 / len(room.background),
                        room.background)
    bg_xy = bg_xy[room.background > 0]

    still_since = None
    long_still_since = None
    history = deque()  # (t, x, y, extent) der groessten Person, letzte WINDOW_S Sekunden
    area = None
    if args.area_file is not None:
        try:
            area = load_area(args.area_file)
        except FileNotFoundError:
            if not args.select_area:
                sys.exit(f"Keine Testflaeche {args.area_file}. Erst: live --select-area --area-file …")
        except (OSError, ValueError, KeyError, OverflowError) as error:
            sys.exit(f"Testflaeche {args.area_file} konnte nicht geladen werden: {error}")

    plt = None
    selector = None
    if not args.no_plot:
        import matplotlib.pyplot as plt
        plt.ion()
        fig, ax = plt.subplots(figsize=(8, 8))
        ax.scatter(bg_xy[:, 0], bg_xy[:, 1], s=2, c="lightgrey", label="Raumkarte")
        scan_plot = ax.scatter([], [], s=2, c="tab:blue", alpha=0.4, label="Scan")
        people_plot = ax.scatter([], [], s=12, c="tab:red")
        labels = []
        ax.plot(0, 0, "k^", ms=10)
        ax.set_aspect("equal")
        ax.set_xlabel("x (m)")
        ax.set_ylabel("y (m)")
        title = ax.set_title("")
        ax.legend(loc="upper right", fontsize=8)
        if args.select_area:
            from matplotlib.widgets import RectangleSelector

            def select_area(press, release):
                nonlocal area, still_since, long_still_since
                coordinates = (press.xdata, release.xdata, press.ydata, release.ydata)
                if None in coordinates or not np.isfinite(coordinates).all():
                    return
                xmin, xmax = sorted(coordinates[:2])
                ymin, ymax = sorted(coordinates[2:])
                if xmin >= xmax or ymin >= ymax:
                    return
                area = (xmin, ymin), (xmax, ymax)
                history.clear()
                still_since = None
                long_still_since = None
                if args.area_file is not None:
                    try:
                        save_area(args.area_file, area)
                    except OSError as error:
                        print(f"Testflaeche konnte nicht gespeichert werden: {error}", file=sys.stderr)
                    else:
                        print(f"Testflaeche gespeichert: {args.area_file}", file=sys.stderr)

            # Keep the widget alive throughout the scan loop.
            selector = RectangleSelector(ax, select_area, button=[1], interactive=True,
                                         minspanx=0.15, minspany=0.15,
                                         props={"facecolor": "tab:green", "alpha": 0.18})
            if area is not None:
                (xmin, ymin), (xmax, ymax) = area
                selector.extents = (xmin, xmax, ymin, ymax)

    lidar = open_lidar(args)
    t_last = time.monotonic()
    try:
        for angles, dists, _ in lidar.iter_scans():
            now = time.monotonic()
            fg = room.foreground(angles, dists)
            pts = polar_to_xy(angles[fg], dists[fg])
            if area is not None:
                lower, upper = area
                pts = pts[np.all((pts >= lower) & (pts <= upper), axis=1)]
            waiting_for_area = args.select_area and area is None
            people = [] if waiting_for_area else cluster(pts, max_gap=args.gap)
            hz = 1.0 / max(now - t_last, 1e-6)
            t_last = now

            # Ueber ein Zeitfenster glaetten: einzelne Umdrehungen sind zu verrauscht.
            status = "niemand"
            hint = False
            extent = None
            still = None
            if waiting_for_area:
                status = "Testflaeche im Plot mit der linken Maustaste aufziehen"
            elif people:
                status = "Cluster wird ausgewertet"
                p = max(people, key=lambda c: c["n"])
                history.append((now, p["x"], p["y"], p["extent"]))
            else:
                history.clear()
            while history and now - history[0][0] > WINDOW_S:
                history.popleft()
            if people and len(history) >= 5:
                h = np.array(history)
                spread = float(np.linalg.norm(h[:, 1:3].std(axis=0)))
                extent = float(np.median(h[:, 3]))
                is_long = extent > args.long_extent
                is_still = spread < args.still_spread
                if is_still:
                    if still_since is None:
                        still_since = now
                else:
                    still_since = None
                still = now - still_since if still_since is not None else 0.0
                status = (f"{'laenglicher Cluster' if is_long else 'kompakter Cluster'} "
                          f"(Laenge {extent:.2f} m), ruhig seit {still:.1f}s")
                if is_long and is_still:
                    if long_still_since is None:
                        long_still_since = now
                    if now - long_still_since >= args.hint_after:
                        hint = True
                        status = f"LiDAR-Hinweis: laenglicher, ruhiger Cluster ({extent:.2f} m)"
                else:
                    long_still_since = None
            else:
                still_since = None
                long_still_since = None

            if args.json:
                print(json.dumps({
                    "t_monotonic_s": now,
                    "cluster_present": bool(people),
                    "lidar_hint": hint,
                    "cluster_extent_m": extent,
                    "cluster_still_s": still,
                }), flush=True)
            else:
                line = " | ".join(f"({c['x']:+.2f},{c['y']:+.2f}) {c['extent']:.2f}m n={c['n']}"
                                  for c in people) or "-"
                print(f"{hz:4.1f} Hz  {len(people)} Objekt(e): {line}  ->  {status}")

            if plt:
                if not plt.fignum_exists(fig.number):
                    break
                all_xy = polar_to_xy(angles[dists > 0], dists[dists > 0])
                scan_plot.set_offsets(all_xy)
                people_plot.set_offsets(np.concatenate([c["points"] for c in people])
                                        if people else np.empty((0, 2)))
                # Grow the view for new scan bounds without zooming in and out.
                ax.update_datalim(all_xy)
                ax.autoscale_view()
                while len(labels) < len(people):
                    labels.append(ax.text(0, 0, "", color="tab:red", fontsize=9, clip_on=True))
                for label, c in zip(labels, people):
                    label.set_position((c["x"], c["y"]))
                    label.set_text(f"{c['extent']:.2f} m")
                    label.set_visible(True)
                for label in labels[len(people):]:
                    label.set_visible(False)
                title.set_text(status)
                plt.pause(0.001)
    except KeyboardInterrupt:
        pass
    finally:
        if selector is not None:
            selector.disconnect_events()
        lidar.close()


def cmd_record(args):
    os.makedirs(args.out, exist_ok=True)
    path = os.path.join(args.out, f"lidar_{time.strftime('%Y%m%d_%H%M%S')}_{args.label}.csv")
    lidar = open_lidar(args)
    n = 0
    print(f"Aufnahme '{args.label}' nach {path} (Strg+C beendet)")
    try:
        with open(path, "w", newline="") as f:
            w = csv.writer(f)
            w.writerow(["t", "rotation", "angle_deg", "dist_m", "quality", "label"])
            for rot, (a, d, q) in enumerate(lidar.iter_scans()):
                t = time.time()
                w.writerows(zip(itertools.repeat(f"{t:.3f}"), itertools.repeat(rot),
                                np.round(a, 3), np.round(d, 4), q, itertools.repeat(args.label)))
                n = rot + 1
                if args.seconds and n and time.time() - os.path.getctime(path) > args.seconds:
                    break
    except KeyboardInterrupt:
        pass
    finally:
        lidar.close()
    print(f"{n} Umdrehungen gespeichert.")


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--port", default="/dev/ttyUSB0")
    p.add_argument("--baud", type=int, default=460800)
    p.add_argument("--sim", action="store_true", help="simulierter Lidar statt Hardware")
    p.add_argument("--map", default=os.path.join(HERE, "room_map.npz"))
    sub = p.add_subparsers(dest="cmd", required=True)

    sub.add_parser("info")
    s = sub.add_parser("scan-room")
    s.add_argument("--rotations", type=int, default=40)
    s = sub.add_parser("live")
    s.add_argument("--no-plot", action="store_true")
    s.add_argument("--select-area", action="store_true", help="Testflaeche im Plot per Maus eingrenzen")
    s.add_argument("--area-file", type=Path, help="Testflaeche als JSON laden und im Plot speichern")
    s.add_argument("--json", action="store_true", help="Ein JSON-Objekt pro Umdrehung ausgeben")
    s.add_argument("--margin", type=float, default=0.15, help="min. Abstand vor der Raumkarte (m)")
    s.add_argument("--min-range", type=float, default=0.4, help="Punkte naeher am Lidar ignorieren (m)")
    s.add_argument("--gap", type=float, default=0.30, help="max. Punktabstand innerhalb einer Person (m)")
    s.add_argument("--still-spread", type=float, default=0.08, help="max. Positionsstreuung (m) fuer 'ruhig'")
    s.add_argument("--long-extent", type=float, default=LONG_CLUSTER_EXTENT_M,
                   metavar="METRES", help="Clusterlaenge fuer 'laenglich' (m, Standard: %(default)s)")
    s.add_argument("--hint-after", "--alarm-after", type=float, default=5.0,
                   help="Sekunden laenglich und ruhig bis zum LiDAR-Hinweis")
    s = sub.add_parser("record")
    s.add_argument("--label", required=True)
    s.add_argument("--out", default=os.path.join(HERE, "..", "data", "lidar"))
    s.add_argument("--seconds", type=float, default=0, help="0 = bis Strg+C")

    args = p.parse_args()
    if args.cmd == "live":
        if args.select_area and args.no_plot:
            p.error("--select-area braucht das Plotfenster")
        if not math.isfinite(args.long_extent) or args.long_extent <= 0:
            p.error("--long-extent muss eine endliche, positive Zahl in Metern sein")
    {"info": cmd_info, "scan-room": cmd_scan_room, "live": cmd_live, "record": cmd_record}[args.cmd](args)


if __name__ == "__main__":
    main()
