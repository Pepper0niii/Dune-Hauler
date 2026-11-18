"""Analog Servo Tester v11 "Chrono": every number in one place (mm, degrees, microseconds).

Chrono's new mechanism is the BALANCE: one printed part per dial, two rims joined by a double hairspring. The inner rim
carries the MIN stop, the outer rim the MAX stop, and the hairspring always pulls the two stops toward each other, so
toward the knob's arm, which sits between them. Each rim is held by a LATCH in the deck: a toothed head on two leaf
springs, pressed into fine teeth on the rim's side. Press a latch's pad and its head slides off the teeth: that stop is
free, and the hairspring brings it to the arm and keeps it there, whichever way you turn the knob. Let go and the head
drops back into the teeth: the stop is locked where the arm was. "Hold MIN, turn to where the servo must stop, let go."
Everything that moves in the deck is a flexure: no pins, no loose springs.

Kept from the earlier designs: the knob turns in its own bearing and drives the pot through v8's floating (Oldham)
coupling; the deck sits on Kelvin's three-ball clamp; the battery slides into a tunnel and docks at the back right.

Frames (as v8): x to the right, y away from you, z up, z = 0 on the top of the PCBs; tester A on the left, B on the
right, each pot at (XP[i], 0), OUT edge facing you. The world (the table) is the same frame lifted by Z0.
Dial angles: degrees counter-clockwise from +x, 1500 us at the back (90), clockwise = longer pulse.
"""
from math import radians, sin, cos, tan, degrees, atan2, hypot, sqrt, pi

# ======================================================================================================== BOARD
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
PILLARS = [(1.0, 1.0, 1.6), (23.05, 2.03, 2.0)]

BATT_L, BATT_W, BATT_H = 90.0, 34.0, 17.0                   # length measured (90), width and height listed
TRX_L, TRX_W, TRX_H = 40.0, 17.0, 10.5                      # the two plugs pushed together: length measured, W/H assumed
TRX_FEMALE = 22.0                                           # measured
LEAD_D = 2.6
TRX_STUB = 8.0

# ======================================================================================================= DESIGN
VERSION = "v11"
NAME = "ANALOG SERVO TESTER"
MODULES = ["A", "B"]
FONT = "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"

TILT = 0.0                                                  # flat (the shared code takes a lean; Chrono has none)
POST_H = 2.5
FLOOR_T = 1.6                                               # the hull's floor
Z0 = 0.0

# --- the scale and the stops ---
US_DEG = POT_DEG / 1000.0
STEP_US = 10                                                # a stop locks every 10 us (the teeth)
P_DEG = STEP_US * US_DEG                                    # 2.7 degrees
TICKS = list(range(1000, 2001, STEP_US))


def ang_of_us(us):
    return 90.0 - (us - 1500.0) * US_DEG


# --- heights ---
F = 12.6                                                    # the wells' floor (its top)
FLOOR_P = 1.6                                               # the floor plate
Z_ANN = F - FLOOR_P - 1.2                                   # the knob's bearing: from here to the floor's top
WELL_D = 6.5
T = F + WELL_D                                              # the deck's top
DECK_T = 2.0
Z_DU = T - DECK_T                                           # the deck's skin, underside

# --- the balance: inner rim (MIN) + double hairspring + outer rim (MAX) ---
RIM_Z = (F + 0.05, F + 2.9)                                 # both rims (they ride 0.05 over the floor)
IN_RIM = (18.7, 20.3)                                       # the inner rim; teeth on its inside face
OUT_RIM = (26.0, 27.6)                                      # the outer rim; teeth on its outside face
TOOTH = dict(depth=0.3, bottom=0.25, flank=0.3)             # a valley: one steep wall, a flat bottom, a 45 degree flank
SPRING = dict(t=0.35, z=(F + 0.3, F + 2.6), blades=2, span=250.0)   # blades: thickness, height; the turn they make
SPRING_PRE = 58.0                                           # wind (deg) when the stops are as close as they can be
DOG = dict(w=3.2, top=F + 6.0)                              # the stops on the rims: width (mm), top
DOG_R = {"min": (18.95, 20.05), "max": (26.25, 27.35)}

# --- the knob: body (bearing, bayonet, the coupling's recess) + crown (grip and arm), v8's coupling ---
FLOAT = 0.8
FIT = 0.2
DRV_D = 8.5
BORE_D = DRV_D + 2 * FLOAT * 2 ** 0.5 + 0.4
SPIGOT_D = BORE_D + 2 * 1.2
BEARING_D = SPIGOT_D + 2 * FIT
RECESS_D = 16.0 + 2 * FLOAT * 2 ** 0.5 + 0.4
DISC_D = FLANGE_D = 16.0
TONGUE_W, SLOT_W, TONGUE_H, SLOT_H = 3.0, 3.2, 1.6, 1.8
FLOOR_Z = 2.0                                               # rel. F: the recess's floor
DISC_Z = (FLOOR_Z, FLOOR_Z + 3.0)
FLANGE_Z = (DISC_Z[1] + 0.2, DISC_Z[1] + 0.2 + 2.8)
LUG_R, LUG_H = SPIGOT_D / 2 + 1.8, 1.6
LUGS = [(270.0, 50.0), (30.0, 24.0)]
INSERT_ANG = 270.0                                          # the body goes in with its key at the front
DRV_Z0 = 9.5                                                # abs
DRV_BORE_TOP = 15.0
LANDS, LAND_INT = 6, 0.08
BODY_R = 10.2                                               # the body above the floor
BODY_Z = (F + 0.3, F + 8.4)
FINGERS = dict(n=3, deg=30.0, z0=F + 3.0, top=F + 10.2, barb=0.35, r_in=RECESS_D / 2, up=(8.9, 9.55))   # the snap
CROWN = dict(r_bore=10.35, r=12.5, z=(F + 3.4, F + 13.4), lip=(F + 8.45, F + 9.4), lip_r=9.65)
KEY = dict(w=2.0, h=0.8, z=(F + 3.6, F + 7.0))              # body -> crown, on the pointer's line
ARM = dict(half=4.0, r=27.45, z=(F + 3.4, F + 6.0), root_r=17.4, root_half=11.0)

# --- the latches: a toothed head on two leaf springs (a parallel guide), part of the deck ---
LATCH = {
    "min": dict(ang=242.0, side=-1, head_u=(17.25, 18.7), head_v=1.6, blade_u=17.55, blade_t=0.30, blade_len=7.0,
                pad_u=(15.4, 17.7), pad_top=F + 5.4),
    "max": dict(ang=300.0, side=1, head_u=(27.6, 28.95), head_v=2.2, blade_u=28.65, blade_t=0.40, blade_len=8.5,
                pad_u=(28.5, 30.7), pad_top=T - 0.5),
}
LATCH_Z = (F + 0.4, F + 2.8)                                # the heads (the rims' toothed band)
BLADE_Z = (F + 0.4, F + 5.0)
PRELOAD = 0.15                                              # the heads are drawn this far into the teeth
RELEASE = 0.55                                              # how far a pressed head moves off the rim
RIB = (18.2, 18.5)                                          # the floor's rib the inner rim turns on

# --- layout: the CASE (a tray), the BRIDGE (the top over the dials, 4 M3 bolts), the HATCH (slides over the battery) ---
PITCH = 66.0
XP = (-PITCH / 2, PITCH / 2)
X_SIDE = 67.0
WELL_R = OUT_RIM[1] + 0.3                                   # the well's bore (the outer rim turns in it)
WELL_WALL = 1.6
WALL = 2.4
FRONT_WALL = 3.2
DECK_GAP = 0.4                                              # the bridge and the hatch inside the case's walls
Y_FRONT = -(WELL_R + WELL_WALL + 1.0 + DECK_GAP + FRONT_WALL)
BAY_Y = (33.0, 33.0 + BATT_W + 0.8)                         # the battery bay, inside
BAY_WALL = (31.4, 33.0)                                     # the wall between the dials and the bay
Y_BACK = BAY_Y[1] + WALL
SPLIT_Y = 31.6                                              # the bridge ends here, the hatch begins
CORNER = 4.0
Z_BOT = -(FLOOR_T + POST_H + PCB_T)                         # the table
PACK_X = (-58.8, -58.8 + BATT_L)                           # a rib stops it at the left
TRX_X = (44.0, 44.0 + TRX_W)                                # the plugs across the bay's right end (along y)
TRX_Y = (BAY_Y[1] - 4.6 - TRX_L, BAY_Y[1] - 4.6)            # male at the front (through the bay's wall), female after
HATCH = dict(groove_z=(T - 1.6, T - 0.6), groove_d=1.0, rib_y=(42.0, 58.0), finger=(14.0, 6.0, 1.2), bump=0.7)
BOLTS = [(-61.0, -23.0), (61.0, -23.0), (-14.0, 28.5), (14.0, 28.5)]
M3_HOLE, M3_CSK, NUT_AF, NUT_T = 3.4, 6.3, 5.7, 2.6
BOLT_L = 12
NUT_Z = T - BOLT_L + 0.8

SEL_LEN, SEL_W, SEL_T = 12.0, 3.6, 1.2
SEL_GAP = 0.3
SEL_PAD_D = 4.0
SEL_POST_TOP = F + 4.6                                      # the Select button's post rises in the well
WIN_PAD = 0.7


def board_to_world(i, bx, by):
    return XP[i] - (by - POT_XY[1]), bx - POT_XY[0]


def pot_xy(i):
    return XP[i], 0.0


def to_world(x, y, z):                  # one frame for everything in Chrono (the table is at Z_BOT)
    return x, y, z


def to_deck(x, y, z):
    return x, y, z


def spring_wind(lo, hi):
    """How far (deg) the hairspring is wound when the stops are set to lo and hi."""
    return SPRING_PRE + (hi - lo) * US_DEG


# ----------------------------------------------------------------------------------------------- sanity checks
assert IN_RIM[0] > RIB[1] + 0.15 and WELL_R - OUT_RIM[1] >= 0.25
assert ARM["r"] < WELL_R - 0.3 and DOG_R["max"][1] < OUT_RIM[1]
