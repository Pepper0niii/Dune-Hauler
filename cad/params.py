"""Analog Servo Tester (working name "Clamp Duo"): every number in one place (mm, degrees).

A one-hand paddle: a slim handle that holds the 7.2 V NiMH pack (door underneath) and a flat head with the two testers,
one above the other. Nothing is stacked: the dial, the gears, the rack and the limit sliders of each tester sit at the
height of the tester's pot shaft (its black knob pulled off).

Frames
  board frame  as before: x from the tester's OUT edge to its IN edge, y from the label edge to the LED edge, z = 0 on
               the top face of the PCB, origin at the PCB's front-left corner (sleeve off, black knob off).
  world frame  each board is turned 180 degrees and placed with  X = TX - x,  Y = TY[i] - y.  So in the world the OUT
               pins point right (+X), the slider lane is at the top of each module, and +Y runs from the handle to the
               head. Module 0 = A (top of the head), module 1 = B (next to the handle).
"""
from math import radians, hypot, sqrt

# ======================================================================================================== BOARD
# Measured by us with a dial caliper (2026-11-15): PCB length and width, the pot shaft, the pot body. The rest
# was read from the same photos: the top views corrected for perspective (the camera height solved from the pot's two
# rivets, which fit to 0.04 mm), the heights from the side view and the caliper's 16.29 mm over the shaft.
PCB_L, PCB_W = 32.37, 28.19                                 # caliper: OUT edge to IN edge, label edge to LED edge
PCB_T = 1.6                                                 # <-- MEASURE (not in the photos; 1.6 assumed)
POT_XY = (19.53, 11.69)                                     # shaft centre (photos, +-0.15)
SHAFT_D = 5.97                                              # caliper, over the knurl
SHAFT_FLAT = None                                           # knurled (18 splines), no flat
SHAFT_TOP = 14.1                                            # side photo 14.2, top views 13.95
POT_TOP = 7.7                                               # top of the collar the shaft comes out of (side photo)
POT_BODY = (11.87, 9.87, 7.5)                               # caliper: along x, along y; frame height (side photo)
POT_DEG = 270.0                                             # how far the shaft turns, end to end (typical)
LED_XY = [(9.5, 25.1), (17.85, 25.1), (26.05, 25.1)]        # Man, Neutral, Auto (photos)
LED_NAMES = ["MAN", "NEUTRAL", "AUTO"]
LED_TOP = 7.0                                               # upper bound (3 mm LEDs); the light pipes stand clear of it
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
IN_TIP = (36.3, 5.8)                                        # ... and end here: on your testers they are bent up ~30 deg
PLUG_W, PLUG_H, PLUG_L = 7.8, 2.54, 14.0

# the battery: DURATRAX DTXC2192 7.2 V 1600 mAh NiMH, six 2/3A cells flat, TRX plug on a 60 mm lead
BATT_L, BATT_W, BATT_H = 90.0, 34.0, 17.0                   # length: we measured 9 cm (listed 86); width,
                                                            # height: listed (the v4 print: the pack fits)
TRX_POCKET = (40.0, 17.0, 10.5)                             # the battery's female TRX plug mated with the male one wired
                                                            # to the testers: length 40 (team: female 22, both 40),
                                                            # width and height assumed

# ======================================================================================================= DESIGN
VERSION = "v7"                                              # bump for every change we will print
NAME = "ANALOG SERVO TESTER"
NAME_LINES = ("ANALOG", "SERVO TESTER")                  # engraved on the battery strip, two lines
MODULES = ["A", "B"]
FONT = "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"

# --- gears: the dial carries two gears. Its small pinion KR (low, beside the PCB's edge) drives the rack (the stop);
# its gear K (in the gear layer) drives, through the idler I, the pot gear P (a follower) ---
M = 0.8
Z_P, Z_I, Z_K = 14, 10, 14
Z_KR = 10                                                   # the rack pinion: smaller than K, so the rack travels less
R_K = M * Z_K / 2
R_KR = M * Z_KR / 2
BACKLASH_CD = 0.10
POT_CD_EXTRA = 0.05                                         # the pot gear runs in a bearing in the lid
FACE = 5.0
KNOB_XY = (26.0, -0.5)                                      # the dial, in front of the pot (board frame)


def _idler_xy():
    (px, py), (kx, ky) = POT_XY, KNOB_XY
    a = M * (Z_K + Z_I) / 2 + BACKLASH_CD                   # K-I
    b = M * (Z_P + Z_I) / 2 + BACKLASH_CD + POT_CD_EXTRA    # P-I
    dx, dy = px - kx, py - ky
    d = hypot(dx, dy)
    t = (a * a - b * b + d * d) / (2 * d)
    h = sqrt(a * a - t * t)
    ux, uy = dx / d, dy / d
    bx, by = kx + ux * t, ky + uy * t
    c1 = (bx - uy * h, by + ux * h)
    c2 = (bx + uy * h, by - ux * h)
    return max((c1, c2), key=lambda c: c[0] + c[1])        # the side away from the rack and the button


IDLER_XY = _idler_xy()

# --- travel, scale, clicks ---
T_TRAVEL = R_KR * radians(POT_DEG * Z_P / Z_K)              # rack travel for the pot's full turn
US_PER_MM = 1000.0 / T_TRAVEL
STEP_US = 25
TOOTH_P = STEP_US / US_PER_MM
TOOTH_H = 0.40
SCALE_REVERSED = False                                      # True if the dial turned clockwise makes the pulse SHORTER


def label_us(us):
    return 3000 - us if SCALE_REVERSED else us


def xw_of_us(us):
    """World X of the fin's centre (= the stop) for a pulse width. 1500 us is at X = TX - KNOB_XY[0]."""
    return TX - KNOB_XY[0] + (us - 1500.0) / US_PER_MM


# --- rack (shuttle), board frame: pitch line below the dial, teeth up ---
RACK_PITCH_Y = KNOB_XY[1] - R_KR - BACKLASH_CD - 0.05       # +0.05: the dial's journal is in a glued-in window
RACK_TIP_Y = RACK_PITCH_Y + M
RACK_ROOT_Y = RACK_PITCH_Y - 1.30 * M
RACK_BACK = 4.0
RISER = 2.2                                                 # the rack's back rises to the arm here (behind gear K)
RACK_FRONT_Y = RACK_ROOT_Y - RACK_BACK                      # front face of the shuttle
RACK_E = 2.5
RACK_LEN = T_TRAVEL + 2 * RACK_E
LANE_Y_B = -14.2                                            # board y of the lane's centre line
FIN_X, FIN_Y = 5.0, 1.8

# --- sliders (as in the first version, the box) ---
SL_L, SL_W, CH_W, SLOT_W = 10.0, 5.8, 6.0, 2.4
STEM_X, STEM_Y = 6.0, 1.8
PAD_X, PAD_Y, PAD_T = 10.0, 5.8, 2.2
TIP = FIN_X / 2
LANE_HALF = T_TRAVEL / 2 + FIN_X / 2 + SL_L
SPRING_PRE = 0.2
PRESS = TOOTH_H + 0.15
CH_H = 4.8

# --- heights (z = 0 at the PCB top) ---
POST_H = 2.5                                                # under the PCB
FLOOR_T = 1.6
Z_FLOOR_TOP = -PCB_T - POST_H
Z_BOT = Z_FLOOR_TOP - FLOOR_T                               # the table
Z_G0 = POT_TOP + 1.5                                        # gear layer
Z_G1 = Z_G0 + FACE
Z_KR0, Z_KR1 = Z_G0 - 0.6 - FACE, Z_G0 - 0.6                 # the rack pinion's layer, under the gear layer
Z_R0, Z_R1 = Z_KR0 - 0.2, Z_KR1 + 0.2                       # rack
Z_CEIL = Z_G1 + 1.0                                         # underside of the top
TOP_T = 2.0
Z_TOP = Z_CEIL + TOP_T
Z_LANE_FLOOR = Z_CEIL - CH_H                                # the sliders' springs ride on this
ARM_Z = (Z_LANE_FLOOR + 0.15, Z_LANE_FLOOR + 1.85)          # the arm from the rack to the fin, through the
                                                            # lane's back wall
Z_SPLIT = 4.0                                               # head: tray below, lid above
FILLET_TOP, FILLET_BOT = 3.0, 2.0

# --- hardware and fits ---
M3_HOLE, M3_CSK, NUT_AF, NUT_T = 3.4, 6.3, 5.7, 2.6
FIT = 0.2
POCKET = 0.35                                               # play round the PCB: the pot gear's bearing places it

# --- layout in the world ---
TX = 30.0                                                   # the dials sit on X = 0
MOD_PITCH = 47.2                                            # tester A's module above B's
TY = [MOD_PITCH, 0.0]                                       # A above B
WALL = 2.2
WIRE_LANE = 12.0                                            # free lane left of the testers: the TRX plugs' wires (v7)
HEAD_X = (min(TX - (KNOB_XY[0] + T_TRAVEL / 2 + RACK_LEN / 2) - 0.5, TX - (KNOB_XY[0] + LANE_HALF)) - WALL - WIRE_LANE,
          TX - OUT_TIP_X + 0.6)
NUM_OFF = 3.0                                               # scale numbers: centre this far past the slot's edge
HEAD_Y = (TY[1] - (PCB_W + POCKET + 1.2 + 0.5) - WALL,
          TY[0] - LANE_Y_B + max(CH_W / 2 + 1.0 + WALL, SLOT_W / 2 + NUM_OFF + 0.9 + FILLET_TOP + 0.3))
# The slab: the two modules on the right (HEAD_X), the battery bay as a strip along the left edge. The pack lies
# along Y; the TRX plugs lie across the bay above it (the "neck"); the door slides out at the bottom edge.
CORNER = 6.0                                                # plan-view corner radius: at 12 the battery strip's
                                                            # corners (the TRX plugs, the pack) broke through the wall
SKIN_MIN = 1.2                                              # the thinnest wall left where a cavity meets a corner
SIDE = 3.0                                                  # the bay's two side walls (the door runs in grooves in them)
BAY_W = BATT_W + 1.8
BAY_L = BATT_L + 1.5
END_T, TOP_END_T = 2.2, 2.2                                 # the bay's bottom wall (the latch) and top wall
LEAD_D = 2.6                                                # the pack's lead: two wires, each about 2.5 mm (team)
LEAD_GAP = 8.0                                              # between the pack's end and the plugs: the lead leaves the
                                                            # middle of the pack's end (team) and turns here
TRX_STUB = 8.0                                              # the male plug's solder joints and heat-shrink, straight
NECK = TRX_POCKET[1] + 0.5 + LEAD_GAP                       # the TRX plugs at the bottom end, the lead's gap above them
BAY_X = (HEAD_X[0] + WALL - SIDE - BAY_W, HEAD_X[0] + WALL - SIDE)
SLAB_X = (BAY_X[0] - SIDE, HEAD_X[1])
_slab_h = END_T + BAY_L + NECK + TOP_END_T
SLAB_Y = ((HEAD_Y[0] + HEAD_Y[1] - _slab_h) / 2, (HEAD_Y[0] + HEAD_Y[1] + _slab_h) / 2)
DOOR_T = 2.0
Z_DOOR_BOT = Z_BOT + 0.5                                    # the door sits 0.5 mm up from the table
Z_DOOR_TOP = Z_DOOR_BOT + DOOR_T
BAY_H = Z_CEIL - Z_DOOR_TOP                                 # the pack lies on the door

# --- dial ---
KNOB_D, KNOB_H = 18.0, 6.5                                  # low: 6.5 leaves room for the M3 screw that holds it
COLLAR_H = 1.5                                              # the dial's journal stands this far above the top
CAP_T = 1.0                                                 # the cap over the dial's screw
K_SHAFT_D = 9.0
