// Project Clamp v16 - v14/v15 geometry, re-cut for Voltaat hardware (3x8x3 bearings, countersunk M3) with two grippers.
// v16 change: the swivel servo is mounted OUTPUT DISC DOWN, so its direction is reversed (YAW_DIR = -1).
// Design A: swivel + lift + grip (3 servos)    Design B: lift + grip (2 servos)
// Set HAS_SWIVEL below to match the build you printed.
// Power the servos from a 6.0-6.8 V BEC rated >= 8 A. Tie its ground to the board ground.
//
// Serial commands (115200 baud), one per line:
//   Y <deg>    swivel, -90..90        (direct drive: arm angle = servo angle)
//   L <deg>    arm angle, -45..45     (the gripper stays level at every angle; -35 = pick height)
//   G <mm>     FINGERTIP opening, 0..110 (toothed jaws: pad opening 0..128)
//   D <mm>     close on a round object of this diameter. Toothed jaws: anything from 36 to 110 mm is centred in the two
//              V's and squeezed 0.8 mm per side; thinner things go between the fingertip pads with G. Silicone: same as G.
//   C          mark contact: the camera saw the skins touch the object at the current opening
//   S <mm>     squeeze each pad this much past the marked contact (camera confirms it)
//   P          demo pick cycle
// Example from an AI/vision host: "Y 12" "L -35" "G 80" ... close until skins touch, "C", then "S 2"
// Toothed jaws, bottle measured by the camera at 89 mm: "L -35" "G 120" (open), drive up, "D 89", "L 10" (lift)

#include <Servo.h>

const bool HAS_SWIVEL = true;           // false for design B (no swivel servo)
const bool TEETH = false;               // true if you fitted the toothed V jaws instead of the silicone ones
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
// teeth (v16 V jaws): a 120 deg toothed V per claw, apex (66, -22), bisector along +y at phi = 0, faces 36 mm; the
// fingertip pad face is at (104.17, -4.29) when phi = 0; phi -34 (120 mm mouth) .. 2.36 (pads meet).
const float PIV_Y = -15.15;
const float TIP_X = TEETH ? 104.17 : 129.0, TIP_Y = TEETH ? -4.29 : -31.5;
const float PHI_MIN = TEETH ? -34.0 : -12.0, PHI_MAX = TEETH ? 2.36 : 14.5;
const float VJ_AX = 66.0, VJ_AY = -22.0, VJ_HALF = 60.0;   // V apex and half-angle (deg)
const float V_SQUEEZE = 0.8;                                 // mm the teeth press into the object, per side
float gapMax = 110;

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
    float cy = PIV_Y + VJ_AX * sin(a) + (VJ_AY - PIV_Y) * cos(a) + d * cos(a);   // object centre y (0 = on the centre line)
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
  y = HAS_SWIVEL ? constrain(y, -90, 90) : 0; l = constrain(l, -45, 45); g = constrain(g, -2, gapMax);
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
  moveTo(0, -35, gapMax, 45);            // pick pose: gripper level, jaws open
  if (TEETH) closeOn(65);                // 500 ml bottle
  else moveTo(0, -35, contactMm - 2 * 2.0);   // 2 mm squeeze per pad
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
