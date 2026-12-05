// Thermalguard wrist enclosure v1 (watch style): parametric base and lid.
// Edit params.scad, not this file. Any parameter can also be overridden on the
// command line, e.g.  openscad -D strap_t=2.0 -D 'mode="base"' -o base.stl enclosure.scad
//
// Coordinates (assembled): x along the forearm, x = 0 at the outer face of
// the elbow-side wall (USB-C side); y across the wrist (strap direction),
// y = 0 at the outer face of the strap wall on the Nano side; z up, z = 0 at
// the case back (against the wrist).
//
// Layout: the Nano lies along x with USB-C toward the elbow; the LIS2DH sits
// beside it toward the hand end, turned so its Gravity plug faces the elbow,
// into open space where the cable can be routed by hand into the space under
// the raised Nano.
//
// Features are axis-aligned boxes made by bx(). Each call echoes part, role,
// name, origin and size so fitcheck.py tests exactly this geometry.
// Roles: "add" = printed material, "shell" = rounded-shell material given to
// the checker as boxes (inner corner fillets as conservative steps), "cut" =
// removed, "env" = keep-out envelope of a board, plug, cable or strap.
//
// mode: "assembly" (default), "base", "lid" (print orientation), "envelopes"

include <params.scad>

mode = "assembly";
$fn = 64;

// ---------- Derived layout ----------
nano_under = hdr_plastic_h + dupont_len + dupont_bend_h + dupont_floor_clr;
r_in = r_out - wall;
z0   = floor_t;

in_l = nano_usb_gap + nano_l + fit_clr;
in_w = nano_side_clr + nano_w + board_gap + sen_w + fit_clr;
L = in_l + 2 * wall;
W = in_w + 2 * wall;

x_nb = wall + nano_usb_gap;
x_ne = x_nb + nano_l;
y_n0 = wall + nano_side_clr;
y_n1 = y_n0 + nano_w;
ync  = (y_n0 + y_n1) / 2;
z_nb = z0 + nano_under;
z_nt = z_nb + nano_pcb_t;
z_ntop = z_nt + nano_top_h;
usb_rec_w = 9.0;                     // [est] USB-C receptacle width, for the top-parts envelope

x_s1 = L - wall - sen_hand_clr;
x_s0 = x_s1 - sen_l;
y_s0 = y_n1 + board_gap;
y_s1 = y_s0 + sen_w;
z_sb = z0 + sen_lift;
z_st = z_sb + sen_pcb_t;
gy   = (y_s0 + y_s1) / 2 + gplug_off;
route_len = cable_r + cable_d + route_extra;

usb_zc   = z_nt + usb_c_above_pcb_top;
notch_z0 = usb_zc - usb_notch_t / 2 - usb_clr;
H = max(usb_zc + usb_notch_t / 2 + usb_clr, z_ntop + top_clr);   // wall top = lid underside

slot_x = strap_w + slot_clr_w;
slot_y = strap_t + slot_clr_t;
tab_wx = slot_x + 2 * tab_side;
tab_ly = slot_y + tab_bar;
xc = L / 2;

snap_z   = H - lip_h + 1.0;
snap_len = 8.0;

// ---------- Helpers ----------
$draw_cuts = false;
module bx(part, role, name, p, s) {
  echo("BOX", part, role, name, p, s);
  if (role == "add" || (role == "cut" && $draw_cuts)) translate(p) cube(s);
}

module rrect(l, w, h, r) {
  translate([r, r, 0]) linear_extrude(h) offset(r = r) square([l - 2 * r, w - 2 * r]);
}

module fillet_steps() {
  n = 32;
  for (cx = [0, 1], cy = [0, 1], i = [0 : n - 1]) {
    xi = i * r_in / n;
    h = r_in - sqrt(r_in * r_in - (r_in - xi) * (r_in - xi));
    px = cx == 0 ? wall + xi : L - wall - xi - r_in / n;
    py = cy == 0 ? wall : W - wall - h;
    bx("base", "shell", str("fillet_", cx, cy, "_", i), [px, py, z0], [r_in / n, h, H - z0]);
  }
}

// ---------- Base ----------
module base_features() {
  // Nano. USB end: free-standing ledges and guides from x_nb on, so nothing sits
  // in the plug's path. Hand end: the same, joined to the walls.
  for (e = [0, 1]) {
    xa = e == 0 ? x_nb : x_ne - nano_end_band;
    xb = e == 0 ? x_nb + nano_end_band : L - wall;
    yo = e == 0 ? y_n0 - fit_clr - 1.5 : wall;
    reach = e == 0 ? 1.0 : 2.0;      // under the PCB; 1 mm at the USB end keeps clear of wide plugs
    bx("base", "add", str("nano_ledge_out_", e), [xa, yo, z0], [xb - xa, y_n0 + reach - yo, z_nb - z0]);
    bx("base", "add", str("nano_ledge_in_", e), [xa, y_n1 - reach, z0], [xb - xa, reach + fit_clr + 1.5, z_nb - z0]);
    bx("base", "add", str("nano_guide_out_", e), [xa, yo, z_nb], [xb - xa, y_n0 - fit_clr - yo, nano_pcb_t + 1.0]);
    bx("base", "add", str("nano_guide_in_", e), [xa, y_n1 + fit_clr, z_nb], [xb - xa, 1.5, nano_pcb_t + 1.0]);
  }
  // LIS2DH: L-shaped ledges under the four corner bands
  for (cx = [0, 1], cy = [0, 1]) {
    xa = cx == 0 ? x_s0 : x_s1 - sen_corner_len;
    ya = cy == 0 ? y_s0 : y_s1 - sen_corner_band;
    bx("base", "add", str("sen_ledge_x_", cx, cy), [xa, ya, z0], [sen_corner_len, sen_corner_band, sen_lift]);
    xb = cx == 0 ? x_s0 : x_s1 - sen_corner_band;
    yb = cy == 0 ? y_s0 : y_s1 - sen_corner_len;
    bx("base", "add", str("sen_ledge_y_", cx, cy), [xb, yb, z0], [sen_corner_band, sen_corner_len, sen_lift]);
  }
  // LIS2DH: stop posts at the corners of both x edges and of the Nano-side edge
  for (cx = [0, 1], cy = [0, 1]) {
    px = cx == 0 ? x_s0 - fit_clr - stop_t : x_s1 + fit_clr;
    py = cy == 0 ? y_s0 : y_s1 - sen_corner_len;
    bx("base", "add", str("sen_stop_x_", cx, cy), [px, py, z0], [stop_t, sen_corner_len, z_st - z0]);
  }
  for (cx = [0, 1]) {
    px = cx == 0 ? x_s0 : x_s1 - sen_corner_len;
    bx("base", "add", str("sen_stop_y_", cx), [px, y_s0 - fit_clr - stop_t, z0], [sen_corner_len, stop_t, z_st - z0]);
  }
  // Strap tabs, flush with the case back, overlapping 1 mm into the shell
  bx("base", "add", "tab_nano_side", [xc - tab_wx / 2, -tab_ly, 0], [tab_wx, tab_ly + 1.0, tab_t]);
  bx("base", "add", "tab_sensor_side", [xc - tab_wx / 2, W - 1.0, 0], [tab_wx, tab_ly + 1.0, tab_t]);
}

module base_cuts() {
  bx("base", "cut", "usb_notch", [-0.01, ync - usb_notch_w / 2, notch_z0], [wall + 0.02, usb_notch_w, H - notch_z0 + 0.01]);
  bx("base", "cut", "slot_nano_side", [xc - slot_x / 2, -slot_y, -0.01], [slot_x, slot_y, tab_t + 0.02]);
  bx("base", "cut", "slot_sensor_side", [xc - slot_x / 2, W, -0.01], [slot_x, slot_y, tab_t + 0.02]);
  for (s = [0, 1]) {
    y = s == 0 ? -0.01 : W - wall - 0.01;
    bx("base", "cut", str("snap_window_", s), [xc - snap_len / 2 - 0.3, y, snap_z - 0.7], [snap_len + 0.6, wall + 0.02, 1.4]);
  }
}

module shell_echo() {
  bx("base", "shell", "floor", [0, 0, 0], [L, W, floor_t]);
  bx("base", "shell", "wall_elbow", [0, 0, 0], [wall, W, H]);
  bx("base", "shell", "wall_hand", [L - wall, 0, 0], [wall, W, H]);
  bx("base", "shell", "wall_strap_nano", [0, 0, 0], [L, wall, H]);
  bx("base", "shell", "wall_strap_sensor", [0, W - wall, 0], [L, wall, H]);
  fillet_steps();
}

module base() {
  shell_echo();
  difference() {
    union() {
      difference() {
        rrect(L, W, H, r_out);
        translate([wall, wall, floor_t]) rrect(L - 2 * wall, W - 2 * wall, H, r_in);
      }
      base_features();
    }
    union() { $draw_cuts = true; base_cuts(); }
  }
}

// ---------- Lid (assembled position) ----------
module lid_features() {
  for (s = [0, 1]) {
    y = s == 0 ? wall + lid_clr : W - wall - lid_clr - lip_t;
    bx("lid", "add", str("lip_", s), [wall + r_in + 1, y, H - lip_h], [L - 2 * (wall + r_in + 1), lip_t, lip_h]);
  }
  // Nano hold-down fingers on the end-band corners. At the USB end they are
  // 1 mm wide, right at the long edges, outside the path of a wide plug.
  for (e = [0, 1], s = [0, 1]) {
    x = e == 0 ? x_nb : x_ne - nano_end_band;
    fw = e == 0 ? 1.0 : 2.0;
    y = s == 0 ? (e == 0 ? y_n0 + 0.2 : y_n0 + 0.4) : (e == 0 ? y_n1 - 0.2 - fw : y_n1 - 0.4 - fw);
    bx("lid", "add", str("nano_finger_", e, s), [x, y, z_nt + finger_gap_nano], [nano_end_band, fw, H - z_nt - finger_gap_nano]);
  }
  // LIS2DH clamp fingers on the corner bands, plus fingers on the stop posts
  zf = z_st + finger_gap_sen;
  for (cx = [0, 1], cy = [0, 1]) {
    xa = cx == 0 ? x_s0 : x_s1 - sen_corner_len;
    ya = cy == 0 ? y_s0 : y_s1 - sen_corner_band;
    bx("lid", "add", str("sen_finger_x_", cx, cy), [xa, ya, zf], [sen_corner_len, sen_corner_band, H - zf]);
    xb = cx == 0 ? x_s0 : x_s1 - sen_corner_band;
    yb = cy == 0 ? y_s0 : y_s1 - sen_corner_len;
    bx("lid", "add", str("sen_finger_y_", cx, cy), [xb, yb, zf], [sen_corner_band, sen_corner_len, H - zf]);
    // posts beside the strap wall sit in the corner fillet: the L finger clamps that corner
    if (cy == 0) {
      px = cx == 0 ? x_s0 - fit_clr - stop_t : x_s1;
      bx("lid", "add", str("sen_finger_post_x_", cx, cy), [px, y_s0, zf], [stop_t + fit_clr, sen_corner_len, H - zf]);
    }
  }
  for (cx = [0, 1]) {
    px = cx == 0 ? x_s0 : x_s1 - sen_corner_len;
    bx("lid", "add", str("sen_finger_post_y_", cx), [px, y_s0 - fit_clr - stop_t, zf], [sen_corner_len, stop_t + fit_clr, H - zf]);
  }
}

module snap_bumps() {
  for (s = [0, 1]) {
    y = s == 0 ? wall + lid_clr : W - wall - lid_clr;
    translate([xc - snap_len / 2, y, snap_z])
      rotate([0, 90, 0]) linear_extrude(snap_len)
        polygon([[-snap_bump, 0], [0, s == 0 ? -snap_bump : snap_bump], [snap_bump, 0]]);
  }
}

module lid() {
  bx("lid", "shell", "plate", [0, 0, H], [L, W, lid_t]);
  translate([0, 0, H]) rrect(L, W, lid_t, r_out);
  lid_features();
  snap_bumps();
}

// ---------- Keep-out envelopes ----------
module envelopes() {
  bx("comp", "env", "nano_pcb", [x_nb, y_n0, z_nb], [nano_l, nano_w, nano_pcb_t]);
  bx("comp", "env", "nano_top_parts", [x_nb + nano_end_band, y_n0, z_nt], [nano_l - 2 * nano_end_band, nano_w, nano_top_h]);
  bx("comp", "env", "nano_usb_receptacle", [x_nb - usb_mouth_overhang, ync - usb_rec_w / 2, z_nt], [nano_end_band + 0.01 + usb_mouth_overhang, usb_rec_w, nano_top_h]);
  bx("comp", "env", "nano_bottom_parts", [x_nb + nano_end_band, y_n0, z_nb - nano_bottom_h], [nano_l - 2 * nano_end_band, nano_w, nano_bottom_h]);
  hx0 = x_nb + hdr_pin1_x - 1.27;
  hlen = 14 * 2.54 + 2.54;
  for (s = [0, 1]) {
    yr = s == 0 ? y_n0 + hdr_row_inset : y_n1 - hdr_row_inset;
    bx("comp", "env", str("header_plastic_", s), [hx0, yr - 1.27, z_nb - hdr_plastic_h], [hlen, 2.54, hdr_plastic_h]);
    bx("comp", "env", str("header_pins_", s), [hx0, yr - 0.4, z_nb - hdr_plastic_h - hdr_pin_below], [hlen, 0.8, hdr_pin_below]);
  }
  yj = y_n1 - hdr_row_inset;
  for (p = jp1_used_pins) {
    px = x_nb + hdr_pin1_x + (p - 1) * 2.54;
    zt = z_nb - hdr_plastic_h;
    bx("comp", "env", str("dupont_pin", p), [px - dupont_sq / 2, yj - dupont_sq / 2, zt - dupont_len], [dupont_sq, dupont_sq, dupont_len]);
    bx("comp", "env", str("dupont_bend_pin", p), [px - dupont_sq / 2, yj - dupont_sq / 2, zt - dupont_len - dupont_bend_h],
       [dupont_sq, dupont_sq, dupont_bend_h]);
  }
  // USB-C plug, fully seated, pointing toward the elbow
  bx("comp", "env", "usb_plug", [x_nb - usb_mouth_overhang - plug_len, ync - plug_w / 2, usb_zc - plug_t / 2], [plug_len, plug_w, plug_t]);

  // LIS2DH
  bx("comp", "env", "sen_pcb", [x_s0, y_s0, z_sb], [sen_l, sen_w, sen_pcb_t]);
  b = sen_corner_band; c = sen_corner_len;
  for (side = ["top", "bottom"]) {
    zz = side == "top" ? z_st : z_sb - sen_bottom_h;
    hh = side == "top" ? sen_h_total - sen_pcb_t : sen_bottom_h;
    bx("comp", "env", str("sen_", side, "_centre"), [x_s0 + b, y_s0 + b, zz], [sen_l - 2 * b, sen_w - 2 * b, hh]);
    bx("comp", "env", str("sen_", side, "_strip_x"), [x_s0 + c, y_s0, zz], [sen_l - 2 * c, sen_w, hh]);
    bx("comp", "env", str("sen_", side, "_strip_y"), [x_s0, y_s0 + c, zz], [sen_l, sen_w - 2 * c, hh]);
  }
  // Gravity plug on the sensor's elbow-side edge, the space in front of it for
  // a hand-made bend, and the corridor along the floor into the bay under the Nano
  bx("comp", "env", "gravity_plug", [x_s0 - gplug_protr, gy - gplug_w / 2, z_st], [gplug_protr, gplug_w, gplug_h]);
  bx("comp", "env", "gravity_route", [x_s0 - gplug_protr - route_len, gy - gplug_w / 2, z0 + 0.01], [route_len, gplug_w, z_st + gplug_h - z0 - 0.01]);
  cx0 = x_nb + nano_end_band + 1.5;
  bx("comp", "env", "gravity_corridor", [cx0, y_n1 - 4.0, z0 + 0.01], [x_s0 - gplug_protr - cx0, gy - gplug_w / 2 - (y_n1 - 4.0), cable_d + 2.0]);

  // Strap through each slot and over its bar
  bx("comp", "env", "strap_over_bar_nano_side", [xc - strap_w / 2, -tab_ly, tab_t], [strap_w, tab_bar, strap_t]);
  bx("comp", "env", "strap_over_bar_sensor_side", [xc - strap_w / 2, W + slot_y, tab_t], [strap_w, tab_bar, strap_t]);
  bx("comp", "env", "strap_in_slot_nano_side", [xc - strap_w / 2, -slot_y + slot_clr_t / 2, 0], [strap_w, strap_t, tab_t]);
  bx("comp", "env", "strap_in_slot_sensor_side", [xc - strap_w / 2, W + slot_clr_t / 2, 0], [strap_w, strap_t, tab_t]);
}

// ---------- Report ----------
echo("DERIVED", "variant", "wrist_v1", "L", L, "W", W, "H", H, "total_h", H + lid_t, "tab_ly", tab_ly, "tab_wx", tab_wx,
     "nano_under", nano_under, "z0", z0, "z_nb", z_nb, "z_nt", z_nt, "z_ntop", z_ntop, "usb_zc", usb_zc,
     "notch_w", usb_notch_w, "notch_z0", notch_z0, "x_nb", x_nb, "x_ne", x_ne, "y_n0", y_n0, "y_n1", y_n1,
     "x_s0", x_s0, "x_s1", x_s1, "y_s0", y_s0, "y_s1", y_s1, "z_sb", z_sb, "z_st", z_st, "ync", ync, "gy", gy,
     "in_l", in_l, "in_w", in_w, "chk_margin", chk_margin, "grav_margin", grav_margin, "fit_clr", fit_clr,
     "lid_clr", lid_clr, "usb_mouth_overhang", usb_mouth_overhang, "plug_w", plug_w, "plug_t", plug_t,
     "slot_x", slot_x, "slot_y", slot_y, "strap_w", strap_w, "strap_t", strap_t, "board_gap", board_gap,
     "xc", xc, "r_in", r_in, "jp1_row_y", y_n1 - hdr_row_inset, "dupont_floor_clr", dupont_floor_clr,
     "gplug_w", gplug_w, "gplug_h", gplug_h, "gplug_protr", gplug_protr, "gplug_off", gplug_off);

// ---------- Output ----------
if (mode == "assembly") {
  color("lightgray") base();
  color("silver", 0.5) lid();
  color("purple", 0.6) envelopes();
} else if (mode == "base") {
  base();
} else if (mode == "lid") {
  translate([0, W, H + lid_t]) rotate([180, 0, 0]) lid();
} else if (mode == "envelopes") {
  envelopes();
}
