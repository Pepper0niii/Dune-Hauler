"""Analog Servo Tester v9 "Track" (an alternative to v8 "Pins"): every number in one place (mm, degrees, us).

Track keeps v8's box, battery, wiring, assembly from above and the floating coupling (the knob turns the pot and
never pushes it). What is new is the stop: no loose pins. Two captive red stops run in a circular channel round each
knob, under a bolted ring (the bezel). Press a stop down, slide it, let go: its teeth lock into the bezel's every
25 us. The knob's arm stops flat against the stop's side.

The notes below are v8's, kept where they still hold.

v8 is a redesign from scratch after the printed v7 jammed (see docs/DESIGN.md, history). What changed in principle:

  * No gears. Each dial sits right over its tester's pot, on the same axis.
  * The pot is never forced. The knob turns in its own bearing in the lid and drives the pot through a floating
    (Oldham) coupling: knob -> disc -> driver -> pot shaft. The disc slides along x on the driver and along y in the
    knob, so the knob's axis and the pot's axis may be up to FLOAT mm apart in any direction with nothing pushing on
    the pot. (v7 held the pot shaft in two bearings at once, one in the lid and the pot's own, and jammed.)
  * The stops are two pins in a ring of holes round each dial. The knob's arm hits a pin; the force goes arm -> pin ->
    lid. The pot only follows.
  * Everything stacks up from above, the right way up: base, testers, lid, bolts, knob, disc, driver, pins.

Frames
  board frame  as measured: x from the tester's OUT edge to its IN edge, y from the label edge to the LED edge, z = 0
               on the top face of the PCB, origin at the PCB's corner (sleeve and black knob off).
  world frame  x to the right, y away from you (to the back), z up, z = 0 on the top of the PCBs. Tester A on the
               left, B on the right, side by side; each board is turned so its OUT edge faces you (the servo plugs go
               in at the front) and its pot sits at (XP[i], 0). A board point (bx, by) is at
               X = XP[i] - (by - POT_XY[1]),  Y = bx - POT_XY[0].
  dial angles  degrees counter-clockwise from +x (maths), seen from above. 1500 us points to the back (90 deg);
               clockwise = longer pulse. The 90 deg in front of each dial (the "dead zone") is never reached.
"""
from math import radians, sin, cos, tan, degrees, atan2, hypot

# ======================================================================================================== BOARD
# Measured by us with a dial caliper (2026-11-15): PCB length and width, the pot shaft, the pot body. The rest
# was read from the same photos: the top views corrected for perspective (the camera height solved from the pot's two
# rivets, which fit to 0.04 mm), the heights from the side view and the caliper's 16.29 mm over the shaft.
PCB_L, PCB_W = 32.37, 28.19                                 # caliper: OUT edge to IN edge, label edge to LED edge
PCB_T = 1.6                                                 # <-- MEASURE (not in the photos; 1.6 assumed)
POT_XY = (19.53, 11.69)                                     # shaft centre (photos, +-0.15)
SHAFT_D = 5.97                                              # caliper, over the knurl
SHAFT_TOP = 14.1                                            # side photo 14.2, top views 13.95
POT_TOP = 7.7                                               # top of the collar the shaft comes out of (side photo)
POT_BODY = (11.87, 9.87, 7.5)                               # caliper: along x, along y; frame height (side photo)
POT_DEG = 270.0                                             # how far the pot turns for 1000-2000 us (assumed, typical)
LED_XY = [(9.5, 25.1), (17.85, 25.1), (26.05, 25.1)]        # Man, Neutral, Auto (photos)
LED_NAMES = ["MAN", "NEUTRAL", "AUTO"]
LED_LETTERS = ["M", "N", "A"]
LED_TOP = 7.0                                               # upper bound (3 mm LEDs)
LED_D = 3.0
BTN_XY = (5.5, 5.5)                                         # Select button (photos)
BTN_TOP = 4.3                                               # top of its cap (photos: a 6 x 6 x 4.3 switch)
BTN_BODY_H, BTN_CAP_D = 3.4, 3.5
HOLES = [(2.2, 26.1), (22.7, 3.0)]                          # the PCB's two mounting holes (kept clear)
OUT_ROWS_Y = (12.0, 14.55, 17.1)                            # output header: -, +, S (photos)
OUT_PAD_X = (4.0, 6.6, 9.2)
OUT_BODY_X = (-0.85, 1.65)                                  # its plastic body overhangs the OUT edge
OUT_TIP_X = -6.6                                            # pin tips (photos)
OUT_PIN_Z = (1.5, 4.04, 6.58)
IN_ROWS_Y = (2.97, 5.47, 8.0)                               # input header: -, +, S (photos)
IN_PAD_X = 29.6
IN_BODY_X = (28.3, 31.4)
IN_BODY_H = 2.8
IN_PIN_BASE = (31.4, 1.8)                                   # (x, z): the IN pins leave the body here ...
IN_TIP = (36.3, 5.8)                                        # ... and end here: on our testers they are bent up
PLUG_W, PLUG_H, PLUG_L = 7.8, 2.54, 14.0
POSTS = [(0.2, 3.5, 0.2, 1.2), (24.6, 27.6, 0.2, 1.8), (0.2, 1.2, 21.5, 27.9), (29.0, 32.1, 24.6, 27.9)]
# ^ the PCB rests on these (board frame x0, x1, y0, y1): its corners, clear of the solder joints (as in v1-v7)
PILLARS = [(0.7, 1.0, 1.6), (23.05, 2.03, 2.0)]             # board frame x, y, diameter: where the lid holds the PCB
                                                            # down (0.3 mm over it): the corner v7 rested the board on
                                                            # (clear of the switch while the lid slides 0.9 mm), and
                                                            # beside the mounting hole at (22.7, 3.0)

# the battery: DURATRAX DTXC2192 7.2 V 1600 mAh NiMH, six 2/3A cells flat, TRX plug on a 60 mm lead
BATT_L, BATT_W, BATT_H = 90.0, 34.0, 17.0                   # length: we measured 9 cm (listed 86); width,
                                                            # height: listed (the v4 print: the pack fits)
TRX_POCKET = (40.0, 17.0, 10.5)                             # the battery's female TRX plug mated with the male one wired
                                                            # to the testers: length 40 (team: female 22, both 40),
                                                            # width and height assumed
LEAD_D = 2.6                                                # the pack's lead: two wires, each about 2.5 mm (team)
TRX_STUB = 8.0                                              # the male plug's solder joints and heat-shrink, straight

# ======================================================================================================= DESIGN
VERSION = "v9"                                              # v9 "Track", an alternative to v8 "Pins"
DESIGN = "Track"
NAME = "ANALOG SERVO TESTER"
MODULES = ["A", "B"]
FONT = "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"

# --- the dial's scale ---
US_DEG = POT_DEG / 1000.0                                   # 0.27 degrees per microsecond
STEP_US = 25                                                # the pins can be set every 25 us
SCALE_REVERSED = False                                      # True if the dial turned clockwise makes the pulse SHORTER


def label_us(us):
    return 3000 - us if SCALE_REVERSED else us


def ang_of_us(us):
    """Dial angle (deg, maths) of the knob's pointer at a pulse width: 1500 at the back, clockwise = longer."""
    return 90.0 - (us - 1500.0) * US_DEG


# --- the stops (Track): two stops slide in a circular channel round each knob, under the bezel ---
R_S = 22.0                                                  # the stops' centre radius
CH = (18.7, 25.3)                                           # the channel (radii) the stops' feet run in
SLOT = (20.85, 23.15)                                       # the bezel's slot (radii): the stops' necks pass up through it
NECK = (21.0, 23.0)                                         # the neck and button (radii); along the arc: BTN_ARC
BTN_ARC = 4.0                                               # (no tab over the bezel: the bezel goes on after the
                                                            # stops, so nothing of a stop may overhang it)
FOOT = (19.0, 25.0)                                         # the foot (radii); along the arc: FOOT_ARC
FOOT_ARC = 8.5
STEP_DEG = STEP_US * US_DEG                                 # 6.75 degrees per click
TOOTH_H, TOOTH_W = 0.35, 3.0                                # the teeth: height, angular width (deg); gap 3.75 deg
PRESS = TOOTH_H + 0.15                                      # how far a stop is pressed down to slide
SPRING_T, SPRING_L, SPRING_PRE = 0.45, 7.5, 0.4             # each stop's two crossed leaf springs
DELTA_US = 37.5                                             # the arm's pointer is 1.5 clicks from the stop's centre,
DELTA = DELTA_US * US_DEG                                   # so a stop at a click stops the pointer on a tick
BTN_HALF = BTN_ARC / R_S * 180.0 / 3.141592653589793 / 2    # half the button's angle
ARM_HALF = DELTA - BTN_HALF                                 # the arm's flat sides are radial, this far from its pointer
BEZEL_T = 2.5
BEZEL_R = (12.4, 26.0)
BEZEL_BOLTS = [(29.0, 30.0), (29.0, 150.0)]                # (radius, angle): two M3 x 10 per bezel
EAR_R = 3.3
NUT_BOSS_D, Z_NB = 9.2, 9.0                                 # the bezel bolts' nut bosses under the top, their bottom
DB_R = 27.0                                                 # the dial boss under the top (holds the channel)
Z_DB = 10.6                                                 # its bottom
Z_CHF = 11.6                                                # the channel's floor
LED_HOLE = 2.4
ANN = (CH[0] - 1.0, DB_R)                                   # (kept for the layout: the bay starts behind DB_R)

# --- the knob (one piece) and the floating coupling. Heights relative to the lid's top (Z_TOP) unless "abs". ---
FLOAT = 0.8                                                 # how far the pot's axis may sit from the knob's, each way
FIT = 0.2                                                   # sliding fits
KNOB_D, KNOB_H = 24.0, 8.4                                  # grip; its bottom 0.3 over the top (on the thrust ring)
KNOB_Z0 = 0.3
ARM_Z = (0.7, 4.1)                                          # the arm (the stop and the pointer)
ARM_R = 22.7                                                # its tip (inside the stops' tabs)
ARM_FACE_R0 = 20.3                                          # the flat sides from here out; a 4 mm root inside
ARM_ROOT_W = 4.0
DRV_D = 8.5                                                 # the driver's shank
BORE_D = DRV_D + 2 * FLOAT * 2 ** 0.5 + 0.4                 # the knob's centre bore: the shank floats in it
SPIGOT_D = BORE_D + 2 * 1.2                                 # the knob's spigot runs in the lid's bearing
BEARING_D = SPIGOT_D + 2 * FIT
RECESS_D = 16.0 + 2 * FLOAT * 2 ** 0.5 + 0.4                # the disc and the driver's flange float in it
DISC_D = 16.0
FLANGE_D = 16.0
TONGUE_W, SLOT_W, TONGUE_H, SLOT_H = 3.0, 3.2, 1.6, 1.8
FLOOR_Z = 2.0                                               # the recess's floor (rel)
DISC_Z = (FLOOR_Z, FLOOR_Z + 3.0)                           # the disc's web (+ its top tongues to +TONGUE_H)
FLANGE_Z = (DISC_Z[1] + 0.2, DISC_Z[1] + 0.2 + 2.8)         # the driver's flange (its slot underneath)
LUG_R, LUG_H = SPIGOT_D / 2 + 1.8, 1.6                      # the bayonet lugs under the lid's bearing
LUGS = [(270.0, 50.0), (30.0, 24.0)]                        # knob frame (pointer at 90): centre angle, width (deg)
INSERT_ANG = 90.0 - (988.0 - 1500.0) * POT_DEG / 1000.0     # the knob goes in with its arm just past 1000 (see
                                                            # INSERT_US below)
DRV_Z0 = 9.5                                                # abs: the driver's bottom (the pot's collar is at 7.7)
DRV_BORE_TOP = 15.0                                         # abs: the shaft's end may be 0.4 higher than drawn
LANDS, LAND_INT = 6, 0.08                                   # the driver grips the knurl on six lands, 0.08 a side

# --- heights (z = 0 at the PCB top) ---
POST_H = 2.5                                                # under the PCB
FLOOR_T = 1.6
Z_FLOOR = -PCB_T - POST_H                                   # top of the base's floor
Z_BOT = Z_FLOOR - FLOOR_T                                   # the table
DOOR_T = 2.0
Z_DOOR_BOT = Z_BOT + 0.5                                    # the door sits 0.5 mm up from the table
Z_DOOR_TOP = Z_DOOR_BOT + DOOR_T
Z_CEIL = Z_DOOR_TOP + BATT_H + 1.4                          # underside of the lid's top (1.4 for the pack's springs)
TOP_T = 2.0
Z_TOP = Z_CEIL + TOP_T
Z_SPLIT = Z_CEIL - 3.0                                      # base below, lid above (the lid's skirt is 5 mm tall)
Z_ANN = Z_TOP - 4.5                                         # bottom of the knob's bearing (4.5 long)
FILLET_TOP, FILLET_BOT = 3.0, 2.0

# --- layout ---
PITCH = 65.0
POT_Y = 1.2                                                 # the pots sit 1.2 mm further back than in v8: room in
                                                            # front of each dial for the parked MIN stop's foot
XP = (-PITCH / 2, PITCH / 2)                                # the pots of A and B (world x; y = 0)
WALL = 2.2
FRONT_WALL = 3.2                                            # the servo windows are in it
Y_FRONT = -(POT_XY[0] - OUT_TIP_X) - 1.6                    # the pins' tips stop 1.6 inside the front face
X_SIDE = 65.0                                               # the slab is 130 wide
BAY_Y0 = POT_Y + ANN[1] + 0.35 + 0.9                                # the bay's front wall: behind the dial bosses, also while
                                                            # the lid is lowered 0.9 mm back (LID_SLIDE)
BAY_WALL = 2.2
BAY_IN = (BAY_Y0 + BAY_WALL, BAY_Y0 + BAY_WALL + BATT_W + 1.8)   # inside the battery bay (y)
BACK_WALL = 3.0                                             # the lid's tongues hook under its inner half
Y_BACK = BAY_IN[1] + BACK_WALL
CORNER = 6.0                                                # plan-view corner radius
SKIN_MIN = 1.2                                              # the thinnest wall where a cavity meets a corner
BAY_X0 = -X_SIDE + WALL                                     # the pack's end against the left wall
BAY_L = BATT_L + 2.5                                        # the pack's slot (the door's hook sits at its left end)
LEAD_GAP = 8.0                                              # between the pack's right end and the stop: the lead's room
TRX_X = (41.5, 41.5 + TRX_POCKET[1])                        # the joined TRX plugs lie across the bay here (along y)
TRX_ROOM_BACK = 6.7                                         # behind the female plug: the pack's lead turns into it
DOOR_X1 = BAY_X0 + BAY_L + 1.0                              # the door ends here; a fixed floor under the plugs

# --- hardware and fits ---
M3_HOLE, M3_CSK, NUT_AF, NUT_T = 3.4, 6.3, 5.7, 2.6
BOLT_L = 10                                                 # M3 x 10 countersunk, from the top into nuts in the base
BOLTS = [(-59.0, -21.5), (0.0, -21.5), (59.0, -21.5), (-58.0, BAY_Y0 - 4.6), (0.0, BAY_Y0 - 4.6)]
TONGUES_X = (-42.0, 0.0, 42.0)                              # the lid hooks under the back wall here
TONGUE_LEN = 14.0
LID_SLIDE = 0.9                                             # the lid goes down this far back, then slides forward
POCKET = 0.25                                               # play round each PCB in its corner guides

# --- the Select button: a flexure in the lid's top (no separate part) ---
SEL_LEN, SEL_W, SEL_T = 14.2, 4.0, 1.2                      # the tongue, root to the stem; 1.2 thick
SEL_GAP = 0.3                                               # between the stem's tip and the switch's cap
SEL_PAD_D = 5.0


def board_to_world(i, bx, by):
    return XP[i] - (by - POT_XY[1]), POT_Y + bx - POT_XY[0]


def pot_xy(i):
    return XP[i], POT_Y


def stop_ang(us, side):
    """Angle (deg) of a stop's centre that stops the pointer at `us`: "min" below the pointer (counter-clockwise of
    it), "max" above (clockwise). They land on the same lattice, half a click off the ticks."""
    return ang_of_us(us) + (DELTA if side == "min" else -DELTA)


FOOT_HALF = FOOT_ARC / R_S * 180.0 / 3.141592653589793 / 2
PARK_ANG = stop_ang(1000, "min") + STEP_DEG                # the MIN stop parked one click past 1000: the knob goes in
INSERT_US = 988.0                                           # with its arm here, which it can only reach while MIN is
                                                            # parked (MIN at 1000 stops it at 1000)
CH_ARC = (stop_ang(2000, "max") - FOOT_HALF - 1.0, PARK_ANG + FOOT_HALF + 1.0)
SLOT_ARC = (stop_ang(2000, "max") - BTN_HALF - 0.6, PARK_ANG + BTN_HALF + 0.6)
