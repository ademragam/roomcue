// Thermalguard wrist enclosure v1: all dimensions in mm.
// First print, sized for a forgiving fit with estimated hardware dimensions.
//
// Every value is tagged with its source:
//   [mfr]        manufacturer data
//   [datasheet]  manufacturer datasheet
//   [retailer]   retailer listing, not the manufacturer
//   [est]        estimate (not measured); change it after trying the real hardware
//   [unverified] assumed component-free area, confirm by looking at the board
//   [design]     design choice
// fitcheck.py checks the nominal values plus the larger/shifted plug cases
// listed in its SCENARIOS table.

// ---------- Print and fit ----------
wall       = 2.0;   // [design]
floor_t    = 2.0;   // [design]
lid_t      = 2.0;   // [design]
fit_clr    = 0.4;   // [design] board pockets and edge guides (forgiving)
lid_clr    = 0.3;   // [design] lid lip to wall
chk_margin = 0.3;   // [design] minimum clearance between any two parts
grav_margin = 1.0;  // [design] minimum clearance around the Gravity plug and its routing space
top_clr    = 2.0;   // [design] lid underside above the tallest Nano part
r_out      = 5.0;   // [design] outer corner radius (inner radius = r_out - wall)

// ---------- Arduino Nano ESP32 (ABX00083), straight Dupont leads ----------
nano_l          = 45.0;  // [mfr]
nano_w          = 18.0;  // [mfr]
nano_pcb_t      = 1.6;   // [est]
nano_top_h      = 3.5;   // [est] tallest top-side part above PCB top (USB-C receptacle)
nano_bottom_h   = 1.5;   // [est] bottom-side parts and solder joints, headers excluded
hdr_plastic_h   = 2.5;   // [est] header plastic strip below the PCB
hdr_pin_below   = 6.0;   // [est] pin length below the plastic
hdr_row_inset   = 1.38;  // [est] pin-row centre from the long PCB edge
hdr_pin1_x      = 4.72;  // [est] pin 1 centre from the USB end
dupont_len      = 14.0;  // [est] straight female Dupont housing length below the plastic
dupont_sq       = 2.6;   // [est] Dupont housing cross-section
dupont_bend_h   = 4.5;   // [est] space below a housing for the wire bend
dupont_floor_clr = 2.0;  // [design] extra floor clearance below the estimated wire bends
nano_end_band   = 1.0;   // [unverified] component-free band at each short end, top and bottom
nano_usb_gap    = 1.5;   // [design] PCB USB-end edge to inner wall: room for a receptacle that
                         //          sticks out past the board edge, plug enters through the notch
nano_side_clr   = 4.0;   // [design] Nano outer long edge to inner wall (keeps the USB notch off the corner)
jp1_used_pins   = [2, 8, 9, 14];  // [datasheet] +3V3, A4, A5, GND; JP1 faces the sensor

// ---------- USB-C (LogiLink 100 W / 20 Gbps cable; plug size unknown) ----------
usb_c_above_pcb_top = 1.75;  // [est] receptacle centre above PCB top
usb_mouth_overhang  = 0.0;   // [est] receptacle mouth beyond the PCB end edge (+ = sticks out)
plug_w        = 12.35;       // [est] overmold width (nominal)
plug_t        = 6.5;         // [est] overmold thickness (nominal)
plug_len      = 22.0;        // [est] overmold + strain relief, for drawing only
usb_notch_w   = 20.0;        // [design] open-top notch width in the elbow wall
usb_notch_t   = 8.0;         // [design] largest plug thickness the notch and lid allow
usb_clr       = 1.0;         // [design] clearance under / over the largest plug

// ---------- DFRobot LIS2DH (SEN0224), turned so its Gravity plug faces the elbow ----------
sen_l           = 26.2;  // [mfr] along the forearm
sen_w           = 26.2;  // [mfr] across the wrist
sen_pcb_t       = 1.6;   // [est]
sen_h_total     = 8.0;   // [retailer] PCB bottom to top of tallest part
sen_bottom_h    = 1.5;   // [est] solder joints below the PCB
sen_corner_band = 1.0;   // [unverified] free band width at each corner, top and bottom
sen_corner_len  = 3.0;   // [unverified] free band length along each edge from a corner
sen_lift        = 2.0;   // [design] PCB underside above the floor
sen_hand_clr    = 2.5;   // [design] sensor hand-side edge to inner wall (clears the corner fillet)
stop_t          = 1.5;   // [design] sensor stop post thickness
gplug_w         = 9.9;   // [est] Gravity PH2.0 plug width (nominal)
gplug_h         = 4.5;   // [est] plug height above sensor PCB top (nominal)
gplug_protr     = 6.0;   // [est] plug + strain relief beyond the sensor edge (nominal)
gplug_off       = 0.0;   // [est] plug centre offset along the sensor edge (nominal)
cable_d         = 2.0;   // [est] Gravity cable bundle thickness
cable_r         = 3.0;   // [est] bend radius when routed by hand
route_extra     = 1.0;   // [design] extra length of the routing space in front of the plug

// ---------- Layout ----------
board_gap = 4.0;   // [design] Nano long edge to sensor edge (the Gravity plug no longer sits here)

// ---------- Strap slots (two, low profile) ----------
strap_w      = 22.0;  // [design] strap width
strap_t      = 2.5;   // [design] strap thickness (largest)
slot_clr_w   = 1.0;   // [design] slot length beyond strap width
slot_clr_t   = 0.6;   // [design] slot width beyond strap thickness
tab_bar      = 2.5;   // [design] outer bar width (the only material beyond the slot)
tab_side     = 2.5;   // [design] tab material beside the slot ends
tab_t        = 3.0;   // [design] tab thickness, flush with the case back

// ---------- Lid ----------
lip_h           = 3.0;  // [design]
lip_t           = 1.2;  // [design]
snap_bump       = 0.4;  // [design] snap bump height on the lip
finger_gap_nano = 0.3;  // [design] lid finger above Nano PCB top
finger_gap_sen  = 0.1;  // [design] lid finger above sensor corners (near-zero clamp)
