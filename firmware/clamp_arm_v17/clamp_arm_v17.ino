// Project Clamp v17 - v16 with 120 mm bent links (pick angle -28.6), discs as measured (55.6 mm), a braced jaw_right support.
// v16 change: the swivel servo is mounted OUTPUT DISC DOWN, so its direction is reversed (YAW_DIR = -1).
// Design A: swivel + lift + grip (3 servos)    Design B: lift + grip (2 servos)
// Set HAS_SWIVEL below to match the build you printed.
// Power the servos from a 6.0-6.8 V BEC rated >= 8 A. Tie its ground to the board ground.
//
// Serial commands (115200 baud), one per line:
//   Y <deg>    swivel, -90..90        (direct drive: arm angle = servo angle)
//   L <deg>    arm angle, -31..29     (the gripper stays level at every angle; -28.6 = pick height, same as v16's -35;
//              the bent links limit the travel: the arm meets the follower below -33, the follower meets the servo above +31)
//   G <mm>     FINGERTIP opening, 0..110 (toothed V-jaws: 0..93)
//   D <mm>     close on a round object of this diameter. Toothed V-jaws: 44..66 mm (200 ml bottle ~48, 330 ml ~59) is
//              centred in the two V's and squeezed 0.8 mm per side; thinner things go between the fingertips with G.
//              Silicone: same as G.
//   C          mark contact: the camera saw the skins touch the object at the current opening
//   S <mm>     squeeze each pad this much past the marked contact (camera confirms it)
//   P          demo pick cycle
// Example from an AI/vision host: "Y 12" "L -28.6" "G 80" ... close until skins touch, "C", then "S 2"
// Toothed V-jaws, 330 ml bottle: "L -28.6" "G 93" (open), drive up to it, "D 59", "L 10" (lift). 200 ml: "D 48".

#include <Servo.h>

const bool HAS_SWIVEL = true;           // false for design B (no swivel servo)
const bool TEETH = false;               // true if you fitted the crab claws (toothed V) instead of the silicone ones
const int PIN_YAW = 8, PIN_LIFT = 9, PIN_GRIP = 10;

// ---- calibrate with the arm assembled ----
const float SERVO_RANGE_DEG = 270.0;   // RDS3225 270 deg version (use 180.0 for the 180 deg one)
const int US_MIN = 500, US_MAX = 2500;
const int YAW_CENTER_US = 1500, YAW_DIR = -1;    // arm straight ahead; -1 because the swivel servo is upside down in v16
const int LIFT_LEVEL_US = 1500, LIFT_DIR = 1;    // arm (and follower) horizontal
const int GRIP_ZERO_US = 1500, GRIP_DIR = 1;     // claws at phi = 0: both grippers sized to a 65 mm bottle here

// claw geometry from cad/clamp_arm_v12.py (v13 uses the same claws): the left claw turns about (0, -15.15); its fingertip skin is at
// (129, -31.5) and its pad skin at (55.5, -32.5) when phi = 0. The right claw mirrors it through the gears.
// silicone: fingertip skin (129, -31.5), phi -12 .. 14.5.
// teeth (v16 crab claws): a 90 deg toothed V inside each curved finger (like a V-block), apex (46, -32), bisector at 88 deg, faces 37 mm;
// the fingertip face is at (77.04, -7.14) when phi = 0; phi -30 (89 mm mouth) .. 5.34 (fingertips meet).
const float PIV_Y = -15.15;
const float TIP_X = TEETH ? 77.04 : 129.0, TIP_Y = TEETH ? -7.14 : -31.5;
const float PHI_MIN = TEETH ? -30.0 : -12.0, PHI_MAX = TEETH ? 5.34 : 14.5;
const float VJ_AX = 46.0, VJ_AY = -32.0, VJ_HALF = 45.0, VJ_BIS = 88.0;   // V apex, half-angle and bisector (deg)
const float V_SQUEEZE = 0.8;                                 // mm the teeth press into the object, per side
float gapMax = 110;
const float PICK_DEG = -28.6;            // v17: 120 mm links; claws at the same height as v16's -35
const float LIFT_MIN = -31.0, LIFT_MAX = 29.0;   // safe travel of the bent links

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
float phiForDiameter(float D) {                    // claw angle at which a round object sits in both V's
  float d = 0.5 * D / sin(radians(VJ_HALF));
  float lo = PHI_MIN - 6, hi = PHI_MAX + 6;
  for (int i = 0; i < 40; i++) {
    float mid = 0.5 * (lo + hi), a = radians(mid);
    float cy = PIV_Y + VJ_AX * sin(a) + (VJ_AY - PIV_Y) * cos(a) + d * sin(radians(VJ_BIS) + a);   // object centre y
    if (cy < 0) lo = mid; else hi = mid;
  }
  return 0.5 * (lo + hi);
}
int toUs(int c, int dir, float deg) {
  return constrain((int)(c + dir * deg * (US_MAX - US_MIN) / SERVO_RANGE_DEG), US_MIN, US_MAX);
}
void writeAll() {
  if (HAS_SWIVEL) yawS.writeMicroseconds(toUs(YAW_CENTER_US, YAW_DIR, yawDeg));
  liftS.writeMicroseconds(toUs(LIFT_LEVEL_US, LIFT_DIR, liftDeg));
  gripS.writeMicroseconds(toUs(GRIP_ZERO_US, GRIP_DIR, phiForTipGap(gapMm)));
}
void moveTo(float y, float l, float g, float degPerSec = 60) {
  y = HAS_SWIVEL ? constrain(y, -90, 90) : 0; l = constrain(l, LIFT_MIN, LIFT_MAX); g = constrain(g, -2, gapMax);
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
