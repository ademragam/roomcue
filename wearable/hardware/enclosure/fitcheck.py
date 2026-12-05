#!/usr/bin/env python3
"""Fit check for the Thermalguard wrist enclosure v1.

Runs OpenSCAD on enclosure.scad, reads the echoed boxes (the geometry that is
exported, with the rounded inner corners as conservative steps) and:
  * finds every overlap between printed parts and the keep-out envelopes of
    the boards, plugs, cables and strap (FAIL),
  * checks that each board can be lowered straight in with its connectors
    plugged (sensor first, then the Nano),
  * lists every clearance below chk_margin with its reason,
  * reports assembled height, Gravity cable clearance and USB-C seating,
  * requires grav_margin (1 mm) around the Gravity plug, the space for a
    hand-made bend in front of it and the floor corridor into the Nano bay,
  * repeats everything for each scenario in SCENARIOS (nominal estimates plus
    larger, shifted plugs),
  * draws section views to sections_<scenario>.png.

Usage: python3 fitcheck.py [path/to/enclosure.scad]
Exit code 1 if anything interferes in any scenario.
"""
import ast
import itertools
import math
import subprocess
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
SCAD = Path(sys.argv[1]) if len(sys.argv) > 1 else HERE / "enclosure.scad"
OUT = SCAD.resolve().parent
EPS = 1e-6

LARGE = {"gplug_w": 12.0, "gplug_h": 6.0, "gplug_protr": 8.0, "cable_d": 2.5, "plug_w": 15.0, "plug_t": 8.0}
SCENARIOS = [
    ("nominal", "estimated dimensions", {}),
    ("large_plus3", "larger Gravity plug shifted +3 mm, cable 2.5 mm, USB-C plug 15 x 8 mm", dict(LARGE, gplug_off=3.0)),
    ("large_minus3", "larger Gravity plug shifted -3 mm, cable 2.5 mm, USB-C plug 15 x 8 mm", dict(LARGE, gplug_off=-3.0)),
    ("usb_proud", "USB-C receptacle 1 mm proud of the board edge, USB-C plug 15 x 8 mm",
     {"usb_mouth_overhang": 1.0, "plug_w": 15.0, "plug_t": 8.0}),
]


def run_openscad(overrides):
    args = ["openscad", "-D", 'mode="assembly"']
    for k, v in overrides.items():
        args += ["-D", f"{k}={v}"]
    with tempfile.TemporaryDirectory() as d:
        out = Path(d) / "a.echo"
        subprocess.run(args + ["-o", str(out), str(SCAD)], check=True, capture_output=True)
        return out.read_text()


def parse(echo):
    boxes, derived = {}, {}
    for line in echo.splitlines():
        if not line.startswith("ECHO: "):
            continue
        vals = ast.literal_eval("[" + line[6:].replace("true", "True").replace("false", "False") + "]")
        if vals[0] == "BOX":
            _, part, role, name, p, s = vals
            boxes[(part, role, name)] = (tuple(p), tuple(s))
        elif vals[0] == "DERIVED":
            it = iter(vals[1:])
            derived = dict(zip(it, it))
    return boxes, derived


def mm(p, s):
    return tuple(p), tuple(p[i] + s[i] for i in range(3))


def subtract(a, c):
    """Box a minus box c -> list of boxes (min, max)."""
    (a0, a1), (c0, c1) = a, c
    if any(c1[i] <= a0[i] or c0[i] >= a1[i] for i in range(3)):
        return [a]
    out, lo, hi = [], list(a0), list(a1)
    for i in range(3):
        if c0[i] > lo[i]:
            b0, b1 = lo[:], hi[:]
            b1[i] = c0[i]
            out.append((tuple(b0), tuple(b1)))
            lo[i] = c0[i]
        if c1[i] < hi[i]:
            b0, b1 = lo[:], hi[:]
            b0[i] = c1[i]
            out.append((tuple(b0), tuple(b1)))
            hi[i] = c1[i]
    return out


def separation(a, b):
    """Per-axis gaps (negative = overlap on that axis) and distance (negative = overlap volume)."""
    gaps = [max(b[0][i] - a[1][i], a[0][i] - b[1][i]) for i in range(3)]
    if all(g < -EPS for g in gaps):
        v = 1.0
        for g in gaps:
            v *= -g
        return gaps, -v
    return gaps, math.sqrt(sum(max(0.0, g) ** 2 for g in gaps))


def group(name):
    for prefix, g in (("nano", "nano"), ("header", "nano"), ("dupont_bend", "dupont_bend"), ("dupont", "dupont"),
                      ("usb_plug", "usb"), ("sen_", "sen"), ("gravity", "gcable"), ("strap", "strap")):
        if name.startswith(prefix):
            return g
    return name


PCB = {"nano_pcb", "sen_pcb"}
BAND_LIMITED = ("nano_top_parts", "nano_bottom_parts", "nano_usb_receptacle", "sen_top_", "sen_bottom_")
CONTACT = ("nano_ledge", "nano_guide", "sen_ledge", "sen_stop", "nano_finger", "sen_finger", "wall_", "floor", "fillet")
# envelope groups that are physically joined or stacked by design
JOINED = {frozenset(p) for p in (("dupont", "nano"), ("dupont_bend", "nano"), ("dupont_bend", "dupont"),
                                 ("gcable", "sen"), ("gcable", "dupont_bend"), ("gcable", "gcable"))}
GRAV = ("gravity_plug", "gravity_route", "gravity_corridor")


def classify(feature, env, dist, gaps, margin, fit_clr):
    if dist < 0:
        return "FAIL", f"overlap {-dist:.3f} mm3"
    if dist >= margin - EPS:
        return None, None
    if env in PCB and feature.startswith(CONTACT):
        return "contact", f"retains PCB (gap {dist:.2f})"
    if env.startswith(BAND_LIMITED) and feature.startswith(CONTACT):
        if dist < EPS:
            return "band", "touches only the free band ([unverified])"
        if max(gaps[0], gaps[1]) >= fit_clr - EPS or dist >= fit_clr - 0.05:
            return "beside", f"beside the PCB edge, {dist:.2f} from on-board parts"
    if feature == "floor" and env in ("gravity_route", "gravity_corridor") and dist < 0.05:
        return "rests", "cable may lie on the floor"
    if feature.startswith("tab_") and env.startswith("strap_over_bar") and dist < EPS:
        return "rests", "strap lies on the tab bar"
    return "CLOSE", f"gap {dist:.2f} < {margin}"


def check(overrides):
    boxes, d = parse(run_openscad(overrides))
    margin, fit_clr, gm = d["chk_margin"], d["fit_clr"], d["grav_margin"]

    cuts = {part: [mm(*v) for (pt, role, _), v in boxes.items() if pt == part and role == "cut"]
            for part in ("base", "lid")}
    solids = {}
    for (part, role, name), v in boxes.items():
        if role not in ("add", "shell"):
            continue
        pieces = [mm(*v)]
        for c in cuts.get(part, []):
            pieces = [q for p in pieces for q in subtract(p, c)]
        solids[(part, name)] = pieces
    envs = {name: mm(*v) for (part, role, name), v in boxes.items() if role == "env"}

    fails, notes = [], []
    for (part, name), pieces in solids.items():
        for env, eb in envs.items():
            best = min(((separation(p, eb)[1], separation(p, eb)[0]) for p in pieces), key=lambda t: t[0])
            status, msg = classify(name, env, best[0], best[1], margin, fit_clr)
            if status == "FAIL":
                fails.append(f"{part}:{name} vs {env}: {msg}")
            elif status:
                notes.append((status, f"{part}:{name} vs {env}: {msg}"))

    for (pa, na), pp in solids.items():
        if pa != "lid":
            continue
        for (pb, nb), qq in solids.items():
            if pb != "base":
                continue
            dist = min(separation(p, q)[1] for p, q in itertools.product(pp, qq))
            if dist < 0:
                fails.append(f"lid:{na} vs base:{nb}: overlap {-dist:.3f} mm3")
            elif dist < d["lid_clr"] - EPS and na != "plate" and not (na.startswith("sen_finger_post") and nb.startswith("sen_stop")):
                notes.append(("CLOSE", f"lid:{na} vs base:{nb}: gap {dist:.2f}"))

    for (a, ab), (b, bb) in itertools.combinations(envs.items(), 2):
        ga, gb = group(a), group(b)
        if ga == gb or frozenset((ga, gb)) in JOINED:
            continue
        dist = separation(ab, bb)[1]
        if dist < 0:
            fails.append(f"{a} vs {b}: overlap {-dist:.3f} mm3")
        elif dist < margin - EPS:
            notes.append(("CLOSE", f"{a} vs {b}: gap {dist:.2f}"))

    # Gravity plug, bend space and corridor: grav_margin to everything rigid
    grav = []
    for g in GRAV:
        gb = envs[g]
        for (part, name), pieces in solids.items():
            if name == "floor" and g != "gravity_plug":
                continue
            if name.startswith("sen_ledge") and g == "gravity_plug":
                continue
            dist = min(separation(p, gb)[1] for p in pieces)
            grav.append((dist, f"{g} to {part}:{name}"))
        for e, eb in envs.items():
            if group(e) in ("sen", "gcable", "dupont_bend"):
                continue
            grav.append((separation(eb, gb)[1], f"{g} to {e}"))
    grav.sort()
    for dist, what in grav:
        if dist < gm - EPS:
            fails.append(f"Gravity clearance {dist:.2f} < {gm}: {what}")

    drops = drop_in(d, solids, envs)
    for label, hits in drops:
        fails += [f"drop-in blocked ({label}): {h}" for h in hits]
    key = key_clearances(d, envs, solids, grav)
    return d, solids, envs, fails, sorted(set(notes)), drops, key


def main():
    results = {}
    any_fail = False
    for name, desc, ov in SCENARIOS:
        d, solids, envs, fails, notes, drops, key = check(ov)
        results[name] = (d, key)
        any_fail |= bool(fails)
        print(f"######## Scenario {name}: {desc}")
        if name == "nominal":
            print("== Derived dimensions (mm)")
            print(f"  case outside       {d['L']:.1f} x {d['W']:.1f} x {d['total_h']:.1f} "
                  "(along forearm x across wrist x height, lid on)")
            print(f"  with strap tabs    {d['L']:.1f} x {d['W'] + 2 * d['tab_ly']:.1f} (tabs {d['tab_wx']:.1f} wide, "
                  f"{d['tab_ly']:.1f} long)")
            print(f"  inside             {d['in_l']:.1f} x {d['in_w']:.1f} x {d['H'] - d['z0']:.1f}")
        for k, v in key:
            print(f"  {k:62s} {v}") if k else print()
        print("== Drop-in assembly (sensor first, then the Nano; each lowered straight down, connectors plugged)")
        for label, hits in drops:
            print(f"  {label:40s} {'clear' if not hits else 'BLOCKED'}")
        print("== Contacts and close calls")
        for status, msg in notes:
            print(f"  [{status}] {msg}")
        print("== Result")
        if fails:
            for f in fails:
                print("  FAIL", f)
            print(f"  {len(fails)} problem(s)")
        else:
            print("  pass: no interference, Gravity clearance >= grav_margin, drop-in clear")
        print()
        draw_sections(d, solids, envs, name, desc)
    return 1 if any_fail else 0


def drop_in(d, solids, envs):
    sen_set = [k for k in envs if group(k) == "sen"] + ["gravity_plug"]
    nano_set = [k for k in envs if group(k) in ("nano", "dupont")]
    res = []
    for label, names, installed in (("LIS2DH with Gravity plug (first)", sen_set, []),
                                    ("Nano with Dupont leads (second)", nano_set, ["gravity_plug", "gravity_corridor"])):
        hits = []
        for n in names:
            b = envs[n]
            sweep = (b[0], (b[1][0], b[1][1], d["H"] + 20))
            for (part, fname), pieces in solids.items():
                if part == "base" and any(separation(p, sweep)[1] < 0 for p in pieces):
                    hits.append(f"{n} hits base:{fname}")
            for o in installed:
                if separation(envs[o], sweep)[1] < d["chk_margin"] - EPS:
                    hits.append(f"{n} passes within {max(0, separation(envs[o], sweep)[1]):.2f} of {o}")
        res.append((label, sorted(set(hits))))
    return res


def key_clearances(d, envs, solids, grav):
    def dist(a, b):
        return separation(a, b)[1]

    out = [("", "")]
    out.append(("== Assembled height (mm)", ""))
    out.append(("Floor", f"{d['z0']:.2f}"))
    out.append(("Under the Nano: header + straight Dupont + wire bend + floor clearance",
                f"{d['nano_under']:.2f} (incl. {d['dupont_floor_clr']:.1f} spare)"))
    out.append(("Nano PCB + tallest top part", f"{d['z_ntop'] - d['z_nb']:.2f}"))
    gov = "largest USB-C plug + clearance" if d["usb_zc"] + 4.0 + 1.0 >= d["z_ntop"] + 2.0 - EPS else "Nano parts + top clearance"
    out.append(("Wall height (set by)", f"{d['H']:.2f} ({gov})"))
    out.append(("Lid", f"{d['total_h'] - d['H']:.2f}"))
    out.append(("Total case height", f"{d['total_h']:.2f}"))
    out.append(("On the wrist with the strap under the case", f"{d['total_h'] + d['strap_t']:.2f}"))
    low = min(v[0][2] for k, v in envs.items() if k.startswith("dupont_bend"))
    out.append(("Lowest Dupont bend zone above floor top", f"{low - d['z0']:.2f}"))
    out.append(("", ""))
    out.append(("== Gravity plug and cable (mm)", ""))
    out.append((f"Plug {d['gplug_w']:.1f} w x {d['gplug_h']:.1f} h x {d['gplug_protr']:.1f} long, offset", f"{d['gplug_off']:+.1f}"))
    for dd, what in grav[:3]:
        out.append((f"Tightest: {what}", f"{dd:.2f}"))
    out.append(("", ""))
    out.append(("== USB-C (mm)", ""))
    up = envs["usb_plug"]
    out.append((f"Plug assumed {d['plug_w']:.2f} x {d['plug_t']:.2f}; notch width / each side",
                f"{d['notch_w']:.1f} / {(d['notch_w'] - (up[1][1] - up[0][1])) / 2:.2f}"))
    out.append(("Plug bottom above notch bottom", f"{up[0][2] - d['notch_z0']:.2f}"))
    out.append(("Plug top below lid underside", f"{d['H'] - up[1][2]:.2f}"))
    near = min((dist(up, p), f"{pt}:{n}") for (pt, n), ps in solids.items() for p in ps)
    out.append(("Nearest case or lid material to the seated plug", f"{near[0]:.2f} ({near[1]})"))
    out.append(("Overmold face to PCB end edge when seated", f"{d['usb_mouth_overhang']:.2f} (receptacle overhang)"))
    out.append(("", ""))
    out.append(("== Strap slots (mm)", ""))
    out.append(("Slot (across x along) / strap", f"{d['slot_y']:.2f} x {d['slot_x']:.2f} / {d['strap_t']:.2f} x {d['strap_w']:.2f}"))
    return out


def draw_sections(d, solids, envs, scen, desc):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    from matplotlib.patches import Rectangle

    colours = {"base": ("#B4B2A9", "#5F5E5A"), "lid": ("#D3D1C7", "#888780"),
               "nano": ("#AFA9EC", "#534AB7"), "sen": ("#AFA9EC", "#534AB7"), "dupont": ("#FAC775", "#854F0B"),
               "dupont_bend": ("#FAC775", "#854F0B"), "usb": ("#FAC775", "#854F0B"),
               "gcable": ("#EF9F27", "#854F0B"), "strap": ("#5DCAA5", "#0F6E56")}
    axes_of = {0: (1, 2), 1: (0, 2), 2: (0, 1)}
    label = "xyz"

    def section(ax, normal, value, hlim, vlim, title):
        h, v = axes_of[normal]
        for (part, name), pieces in solids.items():
            for p in pieces:
                if p[0][normal] - EPS <= value <= p[1][normal] + EPS:
                    f, e = colours[part]
                    ax.add_patch(Rectangle((p[0][h], p[0][v]), p[1][h] - p[0][h], p[1][v] - p[0][v],
                                           facecolor=f, edgecolor=e if not name.startswith("fillet") else f, lw=0.5))
        for name, b in envs.items():
            if b[0][normal] - EPS <= value <= b[1][normal] + EPS:
                f, e = colours[group(name)]
                hatch = "////" if ("bend" in name or "parts" in name or "receptacle" in name or name in ("gravity_route", "gravity_corridor")
                                   or name.startswith(("sen_top", "sen_bottom"))) else None
                ax.add_patch(Rectangle((b[0][h], b[0][v]), b[1][h] - b[0][h], b[1][v] - b[0][v],
                                       facecolor="none" if hatch else f, edgecolor=e, lw=0.8, hatch=hatch, alpha=0.9))
        ax.set_xlim(*hlim)
        ax.set_ylim(*vlim)
        ax.set_aspect("equal")
        ax.set_title(title, fontsize=9)
        ax.set_xlabel(f"{label[h]} (mm)", fontsize=8)
        ax.set_ylabel(f"{label[v]} (mm)", fontsize=8)
        ax.tick_params(labelsize=7)
        ax.grid(alpha=0.2)

    L, W, top = d["L"], d["W"], d["total_h"] + 2
    gp = envs["gravity_plug"]
    gz = (gp[0][2] + gp[1][2]) / 2
    fig, axs = plt.subplots(2, 3, figsize=(17, 10.5))
    section(axs[0][0], 2, gz, (-1, L + 1), (-1, W + 1), f"A: plan cut at Gravity plug height (z = {gz:.1f}); x along forearm")
    section(axs[0][1], 1, d["gy"], (-1, L + 1), (-1, top), f"B: along the forearm through the Gravity plug (y = {d['gy']:.1f})")
    section(axs[0][2], 2, d["z0"] + 2.0, (-1, L + 1), (-1, W + 1), f"C: plan cut near the floor (z = {d['z0'] + 2.0:.1f}): corridor under the Nano")
    section(axs[1][0], 1, d["ync"], (-26, 14), (-1, top), f"D: USB-C end, plug seated in the open notch (y = {d['ync']:.1f})")
    section(axs[1][1], 0, d["x_nb"] + 15.0, (-8, W + 8), (-4, top), f"E: across the wrist (x = {d['x_nb'] + 15.0:.1f})")
    section(axs[1][2], 0, d["xc"], (-7, 5), (-2, 9), "F: strap slot detail, Nano side (x = case centre)")
    fig.suptitle(f"Thermalguard wrist enclosure v1, scenario '{scen}': {desc}. Grey = case, purple = boards, "
                 "amber = plugs/leads/cable, hatched = keep-out or routing space, green = strap", fontsize=9)
    fig.tight_layout()
    fig.savefig(OUT / f"sections_{scen}.png", dpi=120)
    plt.close(fig)


if __name__ == "__main__":
    sys.exit(main())
