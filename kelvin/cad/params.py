"""Analog Servo Tester v12 "Kelvin": every number in one place (mm, degrees, microseconds).

Kelvin is the third design to choose from, drawn from scratch. One idea runs through all of it: exact constraint.
Every part is held in exactly the ways it needs, never twice, so nothing is forced and nothing has to be aligned by hand
(v7 jammed because the pot's shaft was held twice).

  * The deck (the whole top) sits on a Kelvin clamp: one ball in a cone and one in a V-groove at its back corners,
    each with an M3 bolt through it, and a tongue on a dome in the front wall (the flat). No screws at the front.
  * The knob turns in the deck's bearing and drives the pot through the floating (Oldham) coupling of v8.
  * Press-to-slide stops: each stop is ONE printed part (the same for MIN and MAX) clamped round a toothed band on the
    deck. Two leaf springs inside hold its eight teeth in the band's notches: it is locked both ways. Press it down
    and it slides; let go and it locks on the next click.
  * A wedge, 4 degrees toward you: the deck faces your eyes and hands. The battery lies in a compartment at the back
    under a cover that clicks on; the TRX plugs are in there too, so unplugging them is the power switch.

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
VERSION = "v12"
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

# --- the knob's arm: flat sides aimed at the axis ---
ARM_HALF = 5.0                                              # the arm's half-angle (deg)
ARM_R = 26.6

# --- the rail (one per dial, part of the deck): a neck with a band on top. Notches in both side faces of the band,
# one every click. The stops clamp round the band. ---
NECK = (20.0, 24.0)                                         # radii
BAND = (19.0, 25.0)                                         # 1 mm wider than the neck each side
NOTCH_D = 0.6                                               # the notches' depth (radial)
NOTCH_A = 1.5                                               # their half-angle (deg), the same on both faces
TOOTH_A = 1.25                                              # the stop's teeth: 0.25 deg narrower each side
PLAY = NOTCH_A - TOOTH_A
TOOTH_H = 0.45                                              # the teeth's height, from the lips' tops up
TOOTH_REACH = 0.45                                          # into the notches (0.15 short of their bottoms)
PRESS_D = TOOTH_H + 0.2                                     # pressed this far, the teeth are 0.2 below the band
PRESS_MAX = PRESS_D + 0.15                                  # pressed this far, the lips rest on the deck
Z_L0 = T + PRESS_MAX                                        # the lips' underside (locked)
Z_B0 = Z_L0 + 1.2                                           # the band's underside: the lips' tops bear on it
Z_B1 = Z_B0 + 1.2                                           # the band's top
Z_RT = Z_B1

# --- the stops: ONE part for MIN and MAX. A slider clamped round the band: two jaws with four teeth each, lips under
# the band, two leaf springs inside that push it up so its teeth sit in the notches. Press it down: the teeth drop
# below the band and it slides. Let go: it locks, both ways. The arm's push goes arm -> stop -> 8 teeth -> band.
STOP_DEG = 24.25                                            # 5 clicks less 9.5 deg: see NOTCH0
STOP_TEETH = [1.75, 8.5, 15.25, 22.0]                       # the teeth's centres from the stop's clockwise end (deg)
STOP_R = (17.6, 26.4)                                       # its inside and outside faces
JAW_FACE = (BAND[0] - 0.15, BAND[1] + 0.15)                 # the jaws' faces toward the band
LIP_REACH = 0.8                                             # the lips reach this far under the band
END_WALL = 2.0                                              # deg: the solid ends the arm meets
LEAF = dict(t=0.45, gap=0.4, tip_gap=1.2, foot=3.0, preload=0.2)   # two leaf springs (gap: to the jaws and each other)
Z_EW0 = Z_B1 + PRESS_MAX + 0.2                              # the end walls' and the leaves' underside
SADDLE_Z0 = Z_EW0 + LEAF["t"] + PRESS_MAX + LEAF["preload"] + 0.2
STOP_TOP = SADDLE_Z0 + 1.6
ARM_Z = (Z_EW0 + 0.2, SADDLE_Z0 + 1.2)
# MIN locks with its clockwise end on the arm's anticlockwise side, MAX with its anticlockwise end on the arm's
# clockwise side; each is pushed by the arm against the far walls of its notches. For one notch grid to serve both,
# STOP_DEG + 2 ARM_HALF - 2 PLAY is a whole number of clicks.
NOTCH0 = ang_of_us(1500) + ARM_HALF + STOP_TEETH[0] - PLAY  # a notch centre (deg); one every P_DEG
# the window at the front: no band, only the neck. A stop is lowered onto the neck there, pressed and slid out.
WINDOW = (ang_of_us(1000) + ARM_HALF + STOP_DEG + 1.5, 360.0 + ang_of_us(2000) - ARM_HALF - STOP_DEG - 1.5)


def notch_angles():
    """Centres (deg, -90..270) of the band's notches: all outside the window."""
    out, a = [], NOTCH0
    while a - P_DEG > WINDOW[1] - 360.0:
        a -= P_DEG
    while a + NOTCH_A < WINDOW[0] - 0.5:
        if a - NOTCH_A > WINDOW[1] - 360.0 + 0.5:
            out.append(a)
        a += P_DEG
    return out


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

# --- layout (deck frame; the hull's walls are vertical in the world) ---
PITCH = 65.0
XP = (-PITCH / 2, PITCH / 2)
X_SIDE = 67.0                                               # 134 wide
Y_FRONT = -30.5
WALL = 2.4
FRONT_WALL = 3.2
CORNER = 6.0
DECK_GAP = 0.5                                              # the deck and the cover float this far inside the walls
SEAM_Y = 33.0                                               # the deck ends here and the cover begins (0.5 mm seam)
# the battery compartment, behind the dials, under the cover. The TRX plugs lie in it too: the male one comes through
# a notch in the compartment's front wall. Lift the cover and unplug: that is the power switch.
BAY_WALL = (32.0, 34.4)                                     # its front wall (world y)
BAY_Y = (BAY_WALL[1], BAY_WALL[1] + BATT_W + 0.8 + 1.4)     # inside: + 1.4 so the pack passes the cover's ledge
Y_BACK = BAY_Y[1] + WALL
PACK_X = (-62.3, -62.3 + BATT_L)                            # clear of the rounded back-left corner
TRX_X = (38.5, 38.5 + TRX_W)
TRX_Y = (BAY_Y[0] - 11.6, BAY_Y[0] - 11.6 + TRX_L)          # the male 6.4 mm into the bay, the female behind it
BACKSTOP = 0.3                                              # a ledge under the deck's edges, only met if pressed hard
# the cover: a lip along its front edge goes under the deck's back edge and rests on the compartment's wall; two
# snaps at its back edge click into grooves in the back wall; lift it at the thumb notch in the back wall.
COVER = dict(lip_x=52.0, lip_reach=3.4, lip_t=1.2, lip_gap=0.4, snap_x=(10.0, 22.0), snap_w=1.6, slot=0.8,
             bump=0.75, bump_x=4.0, groove=0.5, thumb_w=16.0, thumb_d=4.5)

# --- the Kelvin clamp. The deck sits on two balls at its back corners (one in a cone, one in a V-groove aimed at the
# cone), each with an M3 bolt through it into a nut, and at the front on a tongue resting on a dome in a pocket in the
# front wall (the flat: it only holds the deck up). Over the tongue, the pocket's roof catches the deck if it is lifted.
KELVIN = {"cone": (-60.3, 26.0), "vee": (60.3, 26.0)}
BALL_R = 3.0
BALL_ZC = Z_DU + 0.5                                        # the balls' centre (they hang under the deck)
SEAT_TOP = Z_DU - 0.8                                       # the seats' tops (0.8 under the deck)
M3_HOLE, M3_CSK, NUT_AF, NUT_T = 3.4, 6.3, 5.7, 2.6
BOLT_L = 12
NUT_Z = T - BOLT_L + 0.8                                    # the nut's bottom: the bolt's tip 0.8 below it
FRONT = dict(w=14.0, tip=-28.0, root=-24.0, top=Z_DU - 0.45, t=1.6, roof_gap=0.15, dome_d=4.0, dome_h=0.6,
             dome_y=-27.2, side=0.5, end=0.45)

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
assert WINDOW[1] - WINDOW[0] >= STOP_DEG + 4.0, WINDOW                         # a stop fits in the window
assert abs((WINDOW[0] + WINDOW[1]) / 2 - INSERT_ANG) < 1e-6
assert abs(((STOP_DEG + 2 * ARM_HALF - 2 * PLAY) / P_DEG) % 1.0) < 1e-9          # one notch grid for MIN and MAX
assert all(abs(b - a - P_DEG) < 1e-9 for a, b in zip(STOP_TEETH, STOP_TEETH[1:]))
assert STOP_TEETH[-1] + TOOTH_A < STOP_DEG - 0.5 and STOP_TEETH[0] - TOOTH_A > 0.3
assert JAW_FACE[0] + TOOTH_REACH + 0.15 > BAND[0] and BAND[0] + LIP_REACH < NECK[0] - 0.15
assert to_world(0, -POT_XY[0], -PCB_T - POST_H)[2] >= FLOOR_T - 1e-6
