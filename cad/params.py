"""Every number of Clamp Duo in one place (mm, degrees).

Two parts:
  BOARD  the CCPM Servo Consistency Master as you bought it. These are READ FROM PHOTOS (the shop's top view and the
         maker's bottom view, using the 2.54 mm header pitch as a ruler). Measure your boards ("Measure first" in the
         README), change the numbers here and rebuild. Everything else follows.
  DESIGN the box and the stop mechanism.

Frames
  board frame  x along the board from the OUT edge (left) to the IN edge (right), y from the front edge (the
               "CCPM SERVO CONSISTENCY MASTER" label side) to the back edge (the LED side), z = 0 on the top face of the
               PCB, + up. Origin = front-left corner of the PCB's top face.
  box frame    x as the board frame. y = board y + MOD_Y[i] for module i (0 = A at the front, 1 = B at the back).
               z as the board frame (so z = 0 is the top of both PCBs).
"""
from math import pi, radians, hypot, sqrt, atan2, cos, sin

# ======================================================================================================== BOARD
PCB_L, PCB_W, PCB_T = 31.3, 27.5, 1.6        # read 31.3 x 27.5 from the bottom photo (listing: 46 x 32 x 17 with pins + sleeve)
POT_XY = (20.6, 11.0)                        # centre of the potentiometer shaft (= the original knob)
KNOB0_D = 12.3                               # original black knob: outside diameter of its knurled top part
KNOB0_TOP = 16.0                             # original knob: top of the yellow cap above the PCB top   <-- MEASURE
LED_XY = [(9.3, 24.0), (17.3, 24.0), (25.2, 24.0)]   # Man, Neutral, Auto (3 mm LEDs)
LED_NAMES = ["MAN", "NEUTRAL", "AUTO"]
LED_TOP = 7.0                                # top of the LED domes above the PCB                       <-- MEASURE
LED_D = 3.0
BTN_XY = (5.5, 5.2)                          # 6 x 6 tact switch ("Select"), pins 6.5 apart along x
BTN_TOP = 7.0                                # top of its round plunger above the PCB                     <-- MEASURE
BTN_BODY_H, BTN_CAP_D = 3.5, 3.5
OUT_ROWS_Y = (11.6, 14.1, 16.7)              # output header: -, +, S (S is at the back)
OUT_PAD_X = (3.6, 6.3, 8.9)                  # its three pad columns
OUT_TIP_X = -4.6                             # tips of the output pins (past the left edge)
OUT_PIN_Z = (1.5, 4.04, 6.58)                # the three stacked rows (servo 1-3, all the same signal)
IN_ROWS_Y = (2.4, 4.9, 7.5)                  # input header: -, +, S
IN_PAD_X = 28.9
IN_TIP_X = 40.9                              # tips of the input pins (past the right edge)
IN_BODY_X = (31.3, 33.8)                     # its black plastic hangs past the PCB edge
IN_PIN_Z = 1.4
HOLES = [(2.15, 25.3), (22.0, 3.0)]          # two mounting holes, about 2.3 mm (not used to locate: photo accuracy)
PLUG_W, PLUG_H, PLUG_L = 7.8, 2.54, 14.0     # a servo plug housing (JR / Futaba)

# ======================================================================================================= DESIGN
NAME = "CLAMP DUO"
SUBTITLE = "ANALOG SERVO TESTER  -  HARD STOPS"
MODULES = ["A", "B"]
FONT = "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"

# --- gears (all module 0.8, 20 deg pressure angle) ---
M = 0.8
Z_POT, Z_IDLER, Z_KNOB = 14, 10, 14
R_POT = M * Z_POT / 2                        # 5.6: one mm of rack per 10.2 deg of the pot
BACKLASH_CD = 0.10                           # every centre distance is opened by this much
FACE = 5.0                                   # gear and rack face width
KNOB_XY = (30.0, 1.5)                        # the knob you turn: in front of the pot, clear of the slot and the button


def _idler_xy():
    (px, py), (kx, ky) = POT_XY, KNOB_XY
    a = M * (Z_POT + Z_IDLER) / 2 + BACKLASH_CD
    dx, dy = kx - px, ky - py
    d = hypot(dx, dy)
    h = sqrt(a * a - (d / 2) ** 2)
    ux, uy = dx / d, dy / d
    mx, my = px + dx / 2, py + dy / 2
    return (mx + uy * h, my - ux * h)        # the side away from the rack


IDLER_XY = _idler_xy()

# --- travel and scale ---
POT_DEG = 280.0                              # knob/pot rotation from 1000 to 2000 us (the tester's 1.5 +/- 0.5 ms)
T_TRAVEL = R_POT * radians(POT_DEG)          # rack travel for that rotation (27.4 mm)
US_PER_MM = 1000.0 / T_TRAVEL
X_MID = POT_XY[0]                            # rack (fin) centre at 1500 us
SCALE_REVERSED = False                       # True if turning YOUR tester's knob clockwise makes the pulse SHORTER:
                                             # only the engraved numbers change (2000 on the left, 1000 on the right)
STEP_US = 25                                 # one click of a limit slider. 25 needs resin; use 50 for FDM printing
TOOTH_P = STEP_US / US_PER_MM                # detent pitch (0.68 mm at 25 us)
TOOTH_H = 0.40                               # detent tooth height


def label_us(us):
    """The number engraved at the scale position drawn for `us` (the design assumes clockwise = longer)."""
    return 3000 - us if SCALE_REVERSED else us


def x_of_us(us):
    return X_MID + (us - 1500.0) / US_PER_MM


# --- rack (shuttle) ---
RACK_PITCH_Y = POT_XY[1] + R_POT + BACKLASH_CD          # 16.7
RACK_TIP_Y = RACK_PITCH_Y - M
RACK_ROOT_Y = RACK_PITCH_Y + 1.25 * M
RACK_BACK_Y = RACK_ROOT_Y + 2.8                          # back face of the shuttle
RACK_E = 2.5                                             # teeth beyond the contact zone at each end of travel
RACK_LEN = T_TRAVEL + 2 * RACK_E
FIN_X, FIN_Y = 4.0, 1.8                                  # fin = the stop the sliders block, and the pointer
LANE_Y = RACK_ROOT_Y + 0.1 + FIN_Y / 2                   # centre line of the fin, the slot and the sliders (18.7)

# --- sliders ---
SL_L = 10.0                                  # slider body length along the lane
SL_W = 5.8                                   # across the lane
CH_W = 6.0                                   # slider channel width
SLOT_W = 2.4                                 # slot in the top plate
STEM_X, STEM_Y = 6.0, 1.8
PAD_X, PAD_Y, PAD_T = 10.0, 5.8, 2.2           # pad as wide as the body: the slider prints on its side
TIP = FIN_X / 2                              # pad overhang toward the fin: its point = where the fin stops
LANE_HALF = T_TRAVEL / 2 + FIN_X / 2 + SL_L
LANE_X = (X_MID - LANE_HALF, X_MID + LANE_HALF)

# --- vertical stack (z = 0 at the PCB top) ---
FLOOR_T = 2.0
POST_H = 3.0                                 # under the PCB: room for its solder joints
Z_FLOOR_TOP = -PCB_T - POST_H                # -4.6
Z_BOTTOM = Z_FLOOR_TOP - FLOOR_T             # -6.6
CUP_DEPTH, ROOF_T = 5.0, 3.0                 # knob adapter: grips the top 5 mm of the original knob
GROOVE_W, GROOVE_D = 2.8, 1.7
TONGUE_W, TONGUE_H = 2.4, 1.6
DISC_D, DISC_T = 11.0, 3.4
Z_ROOF = KNOB0_TOP                           # adapter roof (underside) sits on the original knob
Z_ADAPT_TOP = Z_ROOF + ROOF_T
Z_DISC_BOT = Z_ADAPT_TOP + 0.2               # disc body; its tongue hangs into the adapter's groove
Z_DISC_TOP = Z_DISC_BOT + DISC_T
DISC_GROOVE_D = 2.0
P_TONGUE_ENG = 1.3                           # spindle tongue depth in the disc's top groove
Z_DECK_BOT = Z_DISC_TOP + 0.8                # 0.8 to spare if your knob is a little taller
DECK_T = 1.2
Z_DECK_TOP = Z_DECK_BOT + DECK_T
GAP = 0.3
Z_GEAR_BOT = Z_DECK_TOP + GAP
Z_GEAR_TOP = Z_GEAR_BOT + FACE
Z_SEP_BOT = Z_GEAR_TOP + GAP
SEP_T = 1.2
Z_SEP_TOP = Z_SEP_BOT + SEP_T
Z_RACK_BOT, Z_RACK_TOP = Z_DECK_TOP + 0.1, Z_SEP_BOT - 0.1
CH_H = 4.8                                   # slider channel height
Z_CEIL = Z_SEP_TOP + CH_H
TOP_T = 2.0
Z_TOP = Z_CEIL + TOP_T                       # the top face of the box
SPRING_PRE = 0.2                             # slider springs: preload, travel to release the teeth
PRESS = TOOTH_H + 0.15

# --- box outline ---
WALL = 2.2
ENV_X = (X_MID - T_TRAVEL / 2 - RACK_LEN / 2, X_MID + T_TRAVEL / 2 + RACK_LEN / 2)   # where a shuttle can be
BOX_X = (ENV_X[0] - 0.5 - WALL, ENV_X[1] + 0.5 + WALL)
MOD_Y = [11.0, 50.0]
BOX_Y = (0.0, 81.0)
CORNER = 3.0                                 # outside corner radius (plan view)
SCREW_POSTS = [(BOX_X[0] + 3.4, 3.4), (BOX_X[1] - 3.4, 3.4), (BOX_X[0] + 3.4, BOX_Y[1] - 3.4),
               (BOX_X[1] - 3.4, BOX_Y[1] - 3.4)]
SCREW_L = 35                                 # M3 x 35 countersunk, from under the tray into a nut in the lid

# --- hardware fits (the same as the Clamp-Arm / Clamp Box fit tests) ---
M3_HOLE, M3_CSK, NUT_AF, NUT_T = 3.4, 6.3, 5.7, 2.6
FIT = 0.2                                    # running clearance per side for printed parts in printed holes

# --- PCB pocket ---
POCKET = 0.4                                 # play round the PCB
PILLARS = [(1.3, 26.2), (30.0, 26.2), (1.3, 1.3)]          # where the deck presses each PCB down (bare corners)

# --- knob ---
KNOB_D, KNOB_H = 20.0, 12.0
K_SHAFT_D = 10.0
