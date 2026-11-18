"""Analog Servo Tester v10 "Kelvin": every number in one place (mm, degrees, microseconds).

Kelvin is the third design to choose from, drawn from scratch. One idea runs through all of it: exact constraint.
Every part is held in exactly the ways it needs, never twice, so nothing is forced and nothing has to be aligned by hand
(v7 jammed because the pot's shaft was held twice).

  * The deck (the whole top) sits on a Kelvin clamp: one ball in a cone, one in a V-groove, one on a flat. Three M3
    bolts go straight through the three balls. It can only land in one place.
  * The knob turns in the deck's bearing and drives the pot through the floating (Oldham) coupling of v8.
  * One-way stops: each stop is ONE printed part with a built-in spring pawl that rides a toothed rail round the knob.
    Pushed toward the knob's arm it clicks along freely; pushed away (what the arm does when it hits it) the pawl
    jams like a strut. So a knock can only narrow the range, never widen it. To widen it, push the stop's tab.
  * A wedge, 4 degrees toward you: the deck faces your eyes and hands. The battery slides into a tunnel from the left
    side; its TRX plug docks in an open corner at the back right, so unplugging it there is the power switch, and the
    pack charges in place. No battery door, no turning it over.

Frames
  deck frame   x to the right, y away from you, z up along the deck's normal, z = 0 on the top of the PCBs. This is the
               v8 world frame: boards, deck, knobs, stops are all built in it. Tester A on the left, B on the right,
               each pot at (XP[i], 0), OUT edge facing you. A board point (bx, by) is at
               X = XP[i] - (by - POT_XY[1]),  Y = bx - POT_XY[0].
  world frame  the table: z = 0 under the hull, z up. A deck point (x, y, z) is at
               (x, y cos(TILT) - z sin(TILT), y sin(TILT) + z cos(TILT) + Z0).
  dial angles  degrees counter-clockwise from +x seen along the deck's normal. 1500 us points to the back (90 deg);
               clockwise = longer pulse.
"""
from math import radians, sin, cos, tan, degrees, atan2, hypot, sqrt

# ======================================================================================================== BOARD
# The tester (as v8; measured by us 2026-11-15, the rest read from photos; see v8's DESIGN.md, section 5).
PCB_L, PCB_W = 32.37, 28.19                                 # caliper
PCB_T = 1.6                                                 # <-- MEASURE (assumed)
POT_XY = (19.53, 11.69)                                     # photos
SHAFT_D = 5.97                                              # caliper
SHAFT_TOP = 14.1                                            # photos
POT_TOP = 7.7                                               # photos
POT_BODY = (11.87, 9.87, 7.5)                               # caliper (x, y), photos (height)
POT_DEG = 270.0                                             # assumed: the pot's turn for 1000-2000 us
LED_XY = [(9.5, 25.1), (17.85, 25.1), (26.05, 25.1)]        # Man, Neutral, Auto (photos)
LED_LETTERS = ["M", "N", "A"]
LED_TOP, LED_D = 7.0, 3.0
BTN_XY = (5.5, 5.5)                                         # Select (photos)
BTN_TOP, BTN_BODY_H, BTN_CAP_D = 4.3, 3.4, 3.5
HOLES = [(2.2, 26.1), (22.7, 3.0)]
OUT_ROWS_Y = (12.0, 14.55, 17.1)
OUT_PAD_X = (4.0, 6.6, 9.2)
OUT_BODY_X = (-0.85, 1.65)
OUT_TIP_X = -6.6
OUT_PIN_Z = (1.5, 4.04, 6.58)
IN_ROWS_Y = (2.97, 5.47, 8.0)
IN_PAD_X = 29.6
IN_BODY_X = (28.3, 31.4)
IN_BODY_H = 2.8
IN_PIN_BASE = (31.4, 1.8)
IN_TIP = (36.3, 5.8)
PLUG_W, PLUG_H, PLUG_L = 7.8, 2.54, 14.0
POSTS = [(0.2, 3.5, 0.2, 1.2), (24.6, 27.6, 0.2, 1.8), (0.2, 1.2, 21.5, 27.9), (29.0, 32.1, 24.6, 27.9)]
PILLARS = [(1.0, 1.0, 1.6), (23.05, 2.03, 2.0)]             # where the deck holds the PCB down (0.3 over it)

# the battery: DURATRAX DTXC2192 7.2 V 1600 mAh NiMH, TRX plug on a 60 mm lead
BATT_L, BATT_W, BATT_H = 90.0, 34.0, 17.0                   # length measured (90), width and height listed
TRX_L, TRX_W, TRX_H = 40.0, 17.0, 10.5                      # the two plugs pushed together: length measured, W/H assumed
TRX_FEMALE = 22.0                                           # measured: the battery's female plug alone
LEAD_D = 2.6                                                # each of the pack's two lead wires (team)
TRX_STUB = 8.0                                              # the male plug's solder joints and heat-shrink

# ======================================================================================================= DESIGN
VERSION = "v10"
NAME = "ANALOG SERVO TESTER"
MODULES = ["A", "B"]
FONT = "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"

# --- the wedge ---
TILT = 4.0                                                  # the deck leans toward you
Z0 = 7.6                                                    # deck-frame origin's height over the table (see world frame)

# --- the scale ---
US_DEG = POT_DEG / 1000.0
STEP_US = 25                                                # the stops click every 25 us
P_DEG = STEP_US * US_DEG                                    # 6.75 degrees per click
TICKS = list(range(1000, 2001, STEP_US))


def ang_of_us(us):
    """Dial angle (deg) of the knob's pointer at a pulse width: 1500 at the back, clockwise = longer."""
    return 90.0 - (us - 1500.0) * US_DEG


# --- heights in the deck frame ---
T = 13.4                                                    # the deck's top
DECK_T = 2.0
Z_DU = T - DECK_T                                           # the deck's underside
POST_H = 2.5                                                # PCB rests (their tops at -PCB_T)
FLOOR_T = 1.6                                               # the hull's floor (world z 0 .. 1.6)

# --- the rail (one per dial, part of the deck): a dovetail ring, toothed on top in two tracks ---
RAIL_H = 3.0
R_IN_B, R_OUT_B = 19.6, 24.4                                # at the deck
R_IN_T, R_OUT_T = 18.6, 25.4                                # at the top: the dovetail the stops hook under
R_MID = 22.0                                                # inner track (MIN stops) | outer track (MAX stops)
Z_RT = T + RAIL_H                                           # the rail's top (the teeth's tips)
TOOTH_H = 0.5                                               # the teeth: one steep face, one ramp, every P_DEG

# --- the knob's arm (flat sides aimed at the axis) and the stops ---
ARM_HALF = 5.0                                              # the arm's half-angle (deg)
ARM_R = R_OUT_T + 0.5
ARM_Z = (Z_RT + 0.7, Z_RT + 3.4)
STOP_DEG = 27.0                                             # a stop's length along the rail (deg)
STOP_H = 4.6                                                # the saddle's top over the rail's top
STOP_GAP = 0.25                                             # the stop's jaws to the rail
JAW_R = (R_IN_T - 1.4, R_OUT_T + 1.4)                       # the saddle's inner and outer faces
JAW_Z0 = T + 0.5                                            # the jaws' bottom
SADDLE_Z0 = Z_RT + 0.3                                      # the saddle's underside over the teeth
# the pawl: a spring strut in a slot through the saddle; root near the arm's face, tip pointing away from it
PAWL_ROOT_DEG = 2.0                                         # where it leaves the saddle
PAWL_TIP_DEG = 22.0                                         # the tip's locking face (a radial plane)
PAWL_T = 0.8                                                # thickness (it bends this way when it clicks)
PAWL_W = 2.0                                                # width (radial)
PAWL_ROOT_Z = Z_RT + 2.6                                    # its centreline at the root
PAWL_PRELOAD = 0.15                                         # printed this far lower than seated: it presses down
TIP_LEN_DEG = 1.8
TAB = dict(deg=(17.0, 21.0), top=Z_RT + STOP_H + 2.2, w=1.4)   # the tab you push to widen, on the pawl's tip
SLOT_PAD = 0.3                                              # slot through the saddle round the pawl, radially
BRIDGE_DEG = 2.5                                            # the saddle's far end, beyond the slot


def track_r(kind):
    """The pawl's track: MIN stops ride the inner half of the rail's top, MAX stops the outer half."""
    return (R_IN_T, R_MID) if kind == "min" else (R_MID, R_OUT_T)


def tooth_ang(kind, us):
    """Angle of the steep face a stop's pawl locks against so the arm stops the pointer exactly on `us`.
    MIN: the face is PAWL_TIP_DEG + ARM_HALF counter-clockwise of the pointer; MAX: the mirror image."""
    s = 1.0 if kind == "min" else -1.0
    return ang_of_us(us) + s * (PAWL_TIP_DEG + ARM_HALF)


JAW_DEG0 = 8.0                                              # the jaws run from here to STOP_DEG (the near end has none)
MIN_TEETH = [us for us in range(1000 - STEP_US, 2001, STEP_US)]     # 975's ramp is the way on; it has no steep face
MAX_TEETH = [us for us in range(1000, 2001 + STEP_US, STEP_US)]
# the window at the front: the rail is a full ring, but here its sides are straight and its top is low, so a stop is
# lowered onto it from above and slid out of the window toward the arm (the way it clicks). Out of the window, the
# dovetail holds it. MIN stops leave it clockwise, MAX stops counter-clockwise.
WINDOW = (ang_of_us(975) + ARM_HALF + PAWL_TIP_DEG, 360.0 + ang_of_us(2025) - ARM_HALF - PAWL_TIP_DEG)

# --- the knob (one piece) and the floating coupling: v8's, re-heighted. Heights relative to T unless "abs". ---
FLOAT = 0.8
FIT = 0.2
KNOB_D, KNOB_H = 24.0, 10.0
KNOB_Z0 = 0.3
DRV_D = 8.5
BORE_D = DRV_D + 2 * FLOAT * 2 ** 0.5 + 0.4
SPIGOT_D = BORE_D + 2 * 1.2
BEARING_D = SPIGOT_D + 2 * FIT
RECESS_D = 16.0 + 2 * FLOAT * 2 ** 0.5 + 0.4
DISC_D = FLANGE_D = 16.0
TONGUE_W, SLOT_W, TONGUE_H, SLOT_H = 3.0, 3.2, 1.6, 1.8
FLOOR_Z = 2.0
DISC_Z = (FLOOR_Z, FLOOR_Z + 3.0)
FLANGE_Z = (DISC_Z[1] + 0.2, DISC_Z[1] + 0.2 + 2.8)
LUG_R, LUG_H = SPIGOT_D / 2 + 1.8, 1.6
LUGS = [(270.0, 50.0), (30.0, 24.0)]                        # knob frame (pointer at 90): centre, width (deg)
INSERT_ANG = 270.0                                          # the knob goes in with its arm at the front
Z_ANN = 9.8                                                 # abs: the bearing's bottom (the lugs sit under it)
DRV_Z0 = 9.5                                                # abs: the driver's bottom (the pot's collar is at 7.7)
DRV_BORE_TOP = 15.0                                         # abs
LANDS, LAND_INT = 6, 0.08

# --- layout (deck frame) ---
PITCH = 65.0
XP = (-PITCH / 2, PITCH / 2)
X_SIDE = 67.0                                               # 134 wide
Y_FRONT = -30.5                                             # the front face (the rails' ends need the room)
WALL = 2.4
FRONT_WALL = 3.2
CORNER = 8.0
DECK_GAP = 0.5                                              # the deck floats this far inside the walls
TUN_Y = (28.0, 28.0 + BATT_W + 0.8)                         # the battery tunnel, inside (y)
Y_BACK = TUN_Y[1] + WALL
TUN_FRONT_WALL = 2.4
PACK_X = (-61.5, -61.5 + BATT_L)                            # the pack in the tunnel; its lead leaves its right end
BACKSTOP = 0.3                                              # walls under the deck that it only meets when pressed hard
# the TRX dock: the back-right corner is open (top, back and right); the plugs lie in it along y
DOCK_X0, DOCK_Y0 = 46.2, 26.4                               # the deck's notch (over the dock's walls)
TRX_X = (47.4, 47.4 + TRX_W)
TRX_Y = (20.5, 20.5 + TRX_L)                                # male 20.5..38.5 (its front under the deck), female after
CATCH = dict(x=(-63.6, -47.0), bump=(-63.6, -61.8), t=1.8, z=(4.0, 14.0), rise=0.6, slot=0.8)

# --- the Kelvin clamp: deck-frame (x, y) of the cone, the V-groove (axis toward the cone) and the flat ---
KELVIN = {"cone": (-60.0, -19.0), "vee": (60.0, -19.0), "flat": (0.0, 22.0)}
BALL_R = 3.0
BALL_ZC = Z_DU + 0.5                                        # the balls' centre (they hang under the deck)
SEAT_TOP = Z_DU - 0.8                                       # the seats' tops (0.8 under the deck)
M3_HOLE, M3_CSK, NUT_AF, NUT_T = 3.4, 6.3, 5.7, 2.6
BOLT_L = 12                                                 # one length for all three
NUT_Z = T - BOLT_L + 0.8                                    # the nut's bottom: the bolt's tip 0.8 below it

# --- the Select button: a flexure in the deck (v8's) ---
SEL_LEN, SEL_W, SEL_T = 14.2, 4.0, 1.2
SEL_GAP = 0.3
SEL_PAD_D = 5.0

# --- servo windows (v8's) ---
WIN_PAD = 0.7


def board_to_world(i, bx, by):          # board frame -> deck frame (x, y): the name is kept from v8
    return XP[i] - (by - POT_XY[1]), bx - POT_XY[0]


def pot_xy(i):
    return XP[i], 0.0


def to_world(x, y, z):
    t = radians(TILT)
    return x, y * cos(t) - z * sin(t), y * sin(t) + z * cos(t) + Z0


def to_deck(x, y, z):
    t = radians(TILT)
    z -= Z0
    return x, y * cos(t) + z * sin(t), -y * sin(t) + z * cos(t)


# ----------------------------------------------------------------------------------------------- sanity checks
assert WINDOW[1] - WINDOW[0] >= STOP_DEG - JAW_DEG0 + 3.0, WINDOW                # a stop's jaws fit in the window
assert abs((WINDOW[0] + WINDOW[1]) / 2 - INSERT_ANG) < 1e-6
assert PAWL_TIP_DEG + TIP_LEN_DEG / 2 < STOP_DEG - BRIDGE_DEG
assert to_world(0, -POT_XY[0], -PCB_T - POST_H)[2] >= FLOOR_T - 1e-6          # the PCB rests reach the floor
