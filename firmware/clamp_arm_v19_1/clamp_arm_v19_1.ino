// Project Clamp v19.1 - v19's sketch for the v19.1 crab claws: a ROUND CRADLE holds the bottle instead of the 90 deg V, so the D command
// reads the claw angle from a table (worked out from the claws' real outline in cad/clamp_arm_v19_1.py) instead of the V formula.
// Everything else (pins, limits, calibration, commands) is v19's. v19.1's lift and claw limits are the same as v19's.
// Not compiled or run on hardware when it was written (no Arduino toolchain, no servo). Check the numbers below against your arm.
// Design A: swivel + lift + grip (3 servos)    Design B: lift + grip (2 servos)
// Set HAS_SWIVEL below to match the build you printed.
// Power the servos from a 6.0-6.8 V BEC rated >= 8 A. Tie its ground to the board ground.
//
// Serial commands (115200 baud), one per line (unchanged from v17/v18):
//   Y <deg>    swivel, -90..90        (direct drive: arm angle = servo angle)
//   L <deg>    arm angle, LIFT_MIN_DEG..LIFT_MAX_DEG = -31..27 (clamped here; the printed stops are at -33.25 and +29.0)
//   G <mm>     FINGERTIP opening (crab claws: 0..93, clamped to the claw limits below)
//   D <mm>     close on a round object of this diameter. Crab claws (round cradle): 44..66 mm (table 40..70). Silicone: same as G.
//   C          mark contact: the camera saw the skins touch the object at the current opening
//   S <mm>     squeeze each pad this much past the marked contact (camera confirms it)
//   P          demo pick cycle
//
// LIMITS (the point of v19). They are constants, not settings, and they are applied twice: to the angles before they are turned
// into pulses, and to the pulses themselves (limitUs), so a wrong command, a bad calibration number or a bug cannot drive past them.
// Each firmware limit sits inside a printed stop:
//   lift   firmware -31 .. +27   printed stops: arm meets follower at -33.25, follower meets the base housing's bumper block at +29.0 (the servo case is reached at +30.5)
//   grip   crab    -30 .. 3.83   printed stops: claw arc slots at -38 and 4.63 (left claw; the right claw's slots are 1 deg longer)
//   grip   silicone -12 .. 14.45 printed stops: -17.02 and 16.95
// The firmware limits keep ~2-8 deg clear of the stops on purpose: a servo that reaches a stop is already overtorquing.

#include <Servo.h>

const bool HAS_SWIVEL = true;           // false for design B (no swivel servo)
const bool TEETH = false;               // true if you fitted the crab claws (round cradle) instead of the silicone ones
const int PIN_YAW = 8, PIN_LIFT = 9, PIN_GRIP = 10;

// ---- calibrate with the arm assembled ----
const float SERVO_RANGE_DEG = 270.0;   // RDS3225 270 deg version (use 180.0 for the 180 deg one)
const int US_MIN = 500, US_MAX = 2500;
const int YAW_CENTER_US = 1500, YAW_DIR = -1;    // arm straight ahead; -1 because the swivel servo is upside down
const int LIFT_LEVEL_US = 1500, LIFT_DIR = 1;    // arm (and follower) horizontal
const int GRIP_ZERO_US = 1500, GRIP_DIR = 1;     // claws at phi = 0 (the pose both grippers are drawn in)

// ---- claw geometry from cad/clamp_arm_v19_1.py (head frame, mm) ----
// The left claw turns about (0, -12.15) (v18: -15.15: the claw axes are now 24.3 mm apart). The right claw mirrors it through the gears.
// silicone: fingertip skin (129, -31.5), phi -12.02 .. 14.45 (same tip-to-tip range as v18: 115.9 .. -2.6 mm).
// teeth (crab claws): a round two-step cradle inside each curved finger (big curve r 30.5 for 330 ml bottles, a smaller curve r 25
// 2.3 mm deeper in its middle for 200 ml bottles), between the same rim points as v19's V;
// fingertip face (77.04, -7.14) at phi = 0; open limit phi -30 (92.7 mm mouth); fingertips would meet at phi 5.33, the printed stop is 4.63.
const float PIV_Y = -12.15;
const float TIP_X = TEETH ? 77.04 : 129.0, TIP_Y = TEETH ? -7.14 : -31.5;
// HARD LIMITS on the claw angle (deg): inside the printed arc-slot stops.
const float PHI_MIN = TEETH ? -30.0 : -12.0, PHI_MAX = TEETH ? 3.83 : 14.45;
// Claw angle (deg) that holds a round object of diameter D = D_FIRST + i mm in both cradles (cad/clamp_arm_v19_1.py, cradle_grip).
const int D_FIRST = 40, D_COUNT = 31;
const float PHI_FOR_D[D_COUNT] = {
  3.84, 3.22, 2.60, 1.98, 1.37, 0.76, 0.15, -0.46,
  -1.06, -1.67, -2.27, -3.16, -4.02, -4.92, -5.82, -6.68,
  -7.52, -8.33, -9.13, -9.90, -10.66, -11.40, -12.44, -13.42,
  -14.35, -15.25, -16.11, -16.93, -17.73, -18.50, -19.25};
const float V_SQUEEZE = 0.8;                                 // mm the grip ridges press into the object, per side
float gapMax = 110;
const float PICK_DEG = -28.6;            // 120 mm links; claws at the same height as v16's -35
// HARD LIMITS on the lift angle (deg): inside the printed stops (-33.25 arm/follower, +29.0 follower/housing bumper).
const float LIFT_MIN_DEG = -31.0, LIFT_MAX_DEG = 27.0;

Servo yawS, liftS, gripS;
float yawDeg = 0, liftDeg = 0, gapMm = 80;

float tipGap(float phiDeg) {
  float a = radians(phiDeg);
  return -2.0 * (PIV_Y + TIP_X * sin(a) + (TIP_Y - PIV_Y) * cos(a));
}
float phiForTipGap(float g) {                      // bisection: tipGap falls as phi rises
  float lo = PHI_MIN, hi = PHI_MAX;
  for (int i = 0; i < 30; i++) {
    float mid = 0.5 * (lo + hi);
    if (tipGap(mid) > g) lo = mid; else hi = mid;
  }
  return 0.5 * (lo + hi);
}
float phiForDiameter(float D) {                    // claw angle at which a round object sits in both cradles (table, linear between mm)
  float f = constrain(D - D_FIRST, 0.0, D_COUNT - 1.001);
  int i = (int)f;
  float phi = PHI_FOR_D[i] + (PHI_FOR_D[i + 1] - PHI_FOR_D[i]) * (f - i);
  return constrain(phi, PHI_MIN, PHI_MAX);
}
int toUs(int c, int dir, float deg) {
  return constrain((int)(c + dir * deg * (US_MAX - US_MIN) / SERVO_RANGE_DEG), US_MIN, US_MAX);
}
// Pulse limits derived from the hard angle limits (second line of defence: applied to the pulse actually sent).
int limitUs(int c, int dir, float degLo, float degHi, int us) {
  int a = toUs(c, dir, degLo), b = toUs(c, dir, degHi);
  return constrain(us, min(a, b), max(a, b));
}
void writeAll() {
  if (HAS_SWIVEL) yawS.writeMicroseconds(toUs(YAW_CENTER_US, YAW_DIR, yawDeg));
  float lift = constrain(liftDeg, LIFT_MIN_DEG, LIFT_MAX_DEG);
  float phi = constrain(phiForTipGap(gapMm), PHI_MIN, PHI_MAX);
  liftS.writeMicroseconds(limitUs(LIFT_LEVEL_US, LIFT_DIR, LIFT_MIN_DEG, LIFT_MAX_DEG, toUs(LIFT_LEVEL_US, LIFT_DIR, lift)));
  gripS.writeMicroseconds(limitUs(GRIP_ZERO_US, GRIP_DIR, PHI_MIN, PHI_MAX, toUs(GRIP_ZERO_US, GRIP_DIR, phi)));
}
void moveTo(float y, float l, float g, float degPerSec = 60) {
  y = HAS_SWIVEL ? constrain(y, -90, 90) : 0; l = constrain(l, LIFT_MIN_DEG, LIFT_MAX_DEG); g = constrain(g, -2, gapMax);
  float y0 = yawDeg, l0 = liftDeg, g0 = gapMm;
  float span = max(max(fabs(y - y0), fabs(l - l0)), fabs(g - g0));
  int steps = max(1, (int)(span / degPerSec * 50));
  for (int i = 1; i <= steps; i++) {
    float f = (float)i / steps; f = f * f * (3 - 2 * f);
    yawDeg = y0 + (y - y0) * f; liftDeg = l0 + (l - l0) * f; gapMm = g0 + (g - g0) * f;
    writeAll(); delay(20);
  }
}

float contactMm = 63;   // last fingertip opening where the skins touched (set by your vision loop)

void closeOn(float D) {                  // toothed jaws: centre and squeeze a round object; silicone: go to that opening
  if (!TEETH) { moveTo(yawDeg, liftDeg, D); return; }
  contactMm = tipGap(phiForDiameter(D));
  moveTo(yawDeg, liftDeg, tipGap(phiForDiameter(D - 2 * V_SQUEEZE)), 30);
}

void pick() {
  moveTo(0, 0, gapMax);
  moveTo(0, PICK_DEG, gapMax, 45);       // pick pose: gripper level, jaws open
  if (TEETH) closeOn(59);                // 330 ml bottle
  else moveTo(0, PICK_DEG, contactMm - 2 * 2.0);   // 2 mm squeeze per pad
  delay(250);
  moveTo(0, 10, gapMm, 35);              // carry
}

void setup() {
  Serial.begin(115200);
  Serial.setTimeout(50);
  if (HAS_SWIVEL) yawS.attach(PIN_YAW, US_MIN, US_MAX);
  liftS.attach(PIN_LIFT, US_MIN, US_MAX);
  gripS.attach(PIN_GRIP, US_MIN, US_MAX);
  gapMax = TEETH ? tipGap(PHI_MIN) : 110;
  writeAll();
}

void loop() {
  if (!Serial.available()) return;
  char c = Serial.read();
  float v = Serial.parseFloat();
  switch (c) {
    case 'Y': moveTo(v, liftDeg, gapMm); break;
    case 'L': moveTo(yawDeg, v, gapMm); break;
    case 'G': moveTo(yawDeg, liftDeg, v); break;
    case 'C': contactMm = gapMm; break;
    case 'S': moveTo(yawDeg, liftDeg, contactMm - 2 * v, 20); break;
    case 'D': closeOn(v); break;
    case 'P': pick(); break;
  }
}
