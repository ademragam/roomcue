# Thermalguard wrist enclosure v1

Track 2 enclosure for the Arduino Nano ESP32 and DFRobot SEN0224 (LIS2DH).
This package contains the supplied parametric CAD, printable meshes, and
selected design evidence so another builder can inspect and adapt the case.
It is a **first-print prototype with estimated hardware dimensions**, not a
physically verified fit.

## What to download

| File | Purpose |
| --- | --- |
| [Base STL](thermalguard_wrist_v1_base.stl) | Import into a slicer; case back on the bed, open side up. |
| [Lid STL](thermalguard_wrist_v1_lid.stl) | Import into a slicer; outer face on the bed, lip and retaining fingers up. |
| [enclosure.scad](enclosure.scad) + [params.scad](params.scad) | Editable OpenSCAD source; keep both files together. |
| [fitcheck.py](fitcheck.py) | Optional geometric envelope checker and section-image generator. |
| [test_fitcheck.py](test_fitcheck.py) | Basic checker-helper tests; no OpenSCAD needed. |
| [fitcheck_report.txt](fitcheck_report.txt) | Supplied check snapshot for four assumed hardware scenarios. |
| [Nominal sections](sections_nominal.png) | Board placement, USB access, cable corridor, and strap slots. |
| [Slicer preview](slicer_preview.png) | Supplied toolpath evidence at selected heights. |

STL files are triangle meshes, not point clouds. The PNGs are explanatory
sections/toolpaths and cannot be printed as a 3D model. The CAD sources and
base/lid STLs are the useful reconstruction files. The three additional
scenario screenshots were omitted because the report covers those scenarios
and the checker can regenerate the images. No 3MF slicer project or G-code
was supplied.

## Parts and nominal dimensions

- Arduino Nano ESP32 with fitted headers; model board size 45 × 18 mm.
- DFRobot SEN0224; model board size 26.2 × 26.2 mm.
- Compatible four-wire Gravity cable / leads for 3V3, GND, SDA, and SCL.
- USB-C cable for the current USB-powered prototype.
- Wrist strap: 22 mm wide, at most 2.5 mm thick.
- Printed base and snap-on lid. There is no battery mounting provision.

| Model dimension | Nominal value |
| --- | --- |
| Assembled case, excluding strap tabs | 50.9 × 56.6 × 35.35 mm |
| Footprint including strap tabs | 50.9 × 67.8 mm |
| Wall / floor / lid plate thickness | 2 / 2 / 2 mm |
| Space under the Nano | 23 mm for headers, straight Dupont housings, and bends |
| Board pocket clearance / lid clearance | 0.4 / 0.3 mm |
| Strap slot opening | 23 × 3.1 mm |
| USB-C open-top notch width | 20 mm |

These are model dimensions, not measurements of your hardware. The case is
relatively tall because it accommodates straight Dupont leads below the Nano.
The lid STL has a roughly 29.65 mm print-height envelope because of its long
retaining fingers; its outer plate is only 2 mm thick.

All parameters are in millimetres. Source tags in `params.scad` distinguish
manufacturer/datasheet/retailer claims, estimates, unverified component-free
bands, and design choices. These tags came with the supplied model; they
have not been independently checked against physical components. Measure
your actual connectors, headers, and PCB contact areas before printing.

## Print and adjust

1. Load both STLs into your slicer at 100% scale, with millimetres as units.
   Their supplied orientations already place the outside faces on the bed.
2. The supplied preview identifies PrusaSlicer, a CORE One, a 0.4 mm nozzle,
   and a PETG profile. Use a profile suitable for your own printer/material.
   Layer height, infill, perimeter count, temperatures, and exact profile
   version were not supplied; do not treat the picture as a complete recipe.
3. Inspect the strap openings, USB notch, tall fingers, and snap-window roofs
   in your own layer preview. The supplied preview contains no support
   toolpaths; that alone does not establish a successful support-free print.
4. Print and test the base fit before committing to a complete assembly.
   Check whether the lid closes without loading PCB components or cables.

To change the design, edit dimensions such as `strap_w`, `strap_t`,
`dupont_len`, `gplug_*`, and `lid_clr` in `params.scad`. Open `enclosure.scad`
in OpenSCAD. Its `mode` selects `assembly`, `base`, or `lid`; render and
export base and lid separately as STL after changing parameters. Regenerate
both parts together rather than scaling a single STL to fix a local fit.

The optional checker requires the OpenSCAD command-line executable named
`openscad` on PATH and Python with Matplotlib. It checks bounding-box
keep-out envelopes, clearances, and straight drop-in assembly across four
scenarios, and writes `sections_<scenario>.png` beside the CAD source. Its
report is printed to standard output. OpenSCAD was unavailable during this
repository addition, so no new CAD export or full fit-check run is claimed.

## Assembly and sensor orientation

1. With power disconnected, verify the actual pin labels and component-free
   support areas. Use [the wearable wiring table](../../README.md#wiring):
   VCC → 3V3, GND → GND, SDA → A4, SCL → A5. Do not infer pin functions from
   connector position or cable colour alone.
2. Plug the Gravity cable into the LIS2DH. Place the sensor in the hand-end
   pocket with its connector facing the elbow-side free space.
3. Route the cable along the floor into the space below the raised Nano,
   leaving enough slack that closing the case does not pull the connectors.
4. Lower the Nano onto its ledges with USB-C toward the elbow-side notch.
   The model assumes JP1 positions `[2, 8, 9, 14]` for 3V3/A4/A5/GND; verify
   against the actual board labels before using those physical positions.
5. Check USB-C insertion and every retaining finger, then fit the snap lid.
   Thread the strap through both slots and check that neither board rattles.
6. Connect USB and confirm the six-column acceleration stream at 115200 baud.

Case coordinates are x along the forearm, y across the wrist, and z away
from the wrist. **These are not automatically the LIS2DH sensor axes.**
The current firmware intentionally emits the sensor-frame X/Y/Z unchanged:
no axis swap or flip is required just because the PCB is turned in the case.
Record the sensor orientation, worn wrist, and strap direction with training
data. If later fusion requires body-frame axes, measure and document that
transform rather than guessing it from these drawings. Secure mounting helps
keep wrist motion comparable between recording sessions.

## Design evidence and validation limits

![Nominal component and cable sections](sections_nominal.png)

Grey is printed material; purple is electronics; amber is plugs/cables;
hatching marks component or routing keep-out space; green is the strap.
The supplied report says all four scenarios pass its envelope checks:
nominal estimates, a larger Gravity plug shifted ±3 mm with thicker cable
and a 15 × 8 mm USB plug, and a USB receptacle protruding 1 mm. It also
records close contacts and unverified PCB corner bands. A reported pass
only applies to those assumed envelopes, not the real hardware.

![Supplied PrusaSlicer toolpaths](slicer_preview.png)

The selected layers show the internal floor fill at z = 1.2 mm, strap slots
at 2.6 mm, the open USB-C notch at 26 mm, and snap-window roofs at 32.2 mm.
Blue denotes bridge infill, orange overhang perimeters; the caption reports
no red support paths. This is supplied evidence, not a reproduced slice.

Repository checks confirmed that both supplied ASCII STLs contain finite
triangle coordinates, have two incident faces per undirected edge, positive
signed volume, and bounds consistent with the nominal dimensions. The
checker source was parsed and its basic geometry helpers were smoke-tested.
Run those helper tests from `wearable/` with Python:

```sh
python3 -m unittest discover -s hardware/enclosure -p test_fitcheck.py
```

These checks do not prove collision-free CAD, snap durability, printer
performance, or comfort. Physical printing, dimensional calibration, real
connector seating, cable reach, and worn fit remain to be tested.
