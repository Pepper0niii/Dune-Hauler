"""Analog Servo Tester v8: every number in one place (mm, degrees, microseconds).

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
VERSION = "v8"                                              # bump for every change we will print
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


# --- the stop: the knob's arm is a wedge; a pin touches its side when the pin's centre is DELTA_US beyond the pointer.
# The wedge's sides are aimed so that this holds for a pin in either row (its apex is PIN_R / sin(DELTA) from the axis).
PIN_R = 1.8                                                 # the pin's head: radius of the stop surface
DELTA_US = 37.5                                             # 1.5 steps: the holes sit half a step off the scale's ticks,
DELTA = DELTA_US * US_DEG                                   # so a pin stops the pointer exactly on a 25 us tick
APEX = PIN_R / sin(radians(DELTA))
ROWS = (20.5, 24.5)                                         # the two rows of holes; neighbouring holes alternate rows
HOLE_US = [1000 - DELTA_US + STEP_US * k for k in range(int((1000 + 2 * DELTA_US) / STEP_US) + 1)]   # 962.5 .. 2037.5


def hole_row(k):
    return ROWS[k % 2]


PIN_HOLE = 2.7                                              # through the lid's ring; the pin's split shank is 2.8 free
PIN_SHANK, PIN_BULGE = 2.8, 2.95
PIN_HEAD_H, PIN_CAP_D, PIN_CAP_H = 4.9, 4.4, 1.5
ANN = (ROWS[0] - PIN_HOLE / 2 - 1.0, ROWS[1] + PIN_HOLE / 2 + 1.0)   # the thick ring under the top that holds the pins

# --- the knob (one piece) and the floating coupling. Heights relative to the lid's top (Z_TOP) unless "abs". ---
FLOAT = 0.8                                                 # how far the pot's axis may sit from the knob's, each way
FIT = 0.2                                                   # sliding fits
KNOB_D, KNOB_H = 24.0, 8.4                                  # grip; its bottom 0.3 over the top (on the thrust ring)
KNOB_Z0 = 0.3
ARM_Z = (0.7, 4.1)                                          # the arm (the stop and the pointer)
ARM_R = 26.0                                                # its tip
ARM_ROOT_W, ARM_ROOT_R = 4.0, 18.6                          # inside the pins' reach the arm is wider (strength)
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
INSERT_ANG = 270.0                                          # the knob goes in with its pointer at the front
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
Z_ANN = Z_TOP - 4.5                                         # bottom of the pin ring and the bearing (4.5 long)
FILLET_TOP, FILLET_BOT = 3.0, 2.0

# --- layout ---
PITCH = 65.0
XP = (-PITCH / 2, PITCH / 2)                                # the pots of A and B (world x; y = 0)
WALL = 2.2
FRONT_WALL = 3.2                                            # the servo windows are in it
Y_FRONT = -(POT_XY[0] - OUT_TIP_X) - 1.6                    # the pins' tips stop 1.6 inside the front face
X_SIDE = 65.0                                               # the slab is 130 wide
BAY_Y0 = ANN[1] + 0.35 + 0.9                                # the bay's front wall: behind the pin rings, also while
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
    return XP[i] - (by - POT_XY[1]), bx - POT_XY[0]


def pot_xy(i):
    return XP[i], 0.0
