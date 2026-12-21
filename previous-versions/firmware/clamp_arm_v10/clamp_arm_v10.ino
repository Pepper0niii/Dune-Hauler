// Project Clamp v10 - rack-and-pinion gripper (no hinges in the gripper)
// Design A: swivel + lift + grip (3 servos)    Design B: lift + grip (2 servos)
// Set HAS_SWIVEL below to match the build you printed.
// Power the servos from a 6.0-6.8 V BEC rated >= 8 A. Tie its ground to the board ground.
//
// Serial commands (115200 baud), one per line:
//   Y <deg>    swivel, -67..67      (arm angle on the car, not servo angle; gears are 2:1)
//   L <deg>    arm lift, -45..45
//   G <mm>     FINGERTIP opening, 0..81 (pads are 2 mm wider; tips meet first)
//   C          mark contact: the camera saw the skins touch the object at the current opening
//   S <mm>     squeeze each pad this much past the marked contact (camera confirms it)
//   P          demo pick cycle
// Example from an AI/vision host: "Y 12" "L -35" "G 70" ... close until skins touch, "C", then "S 2"

#include <Servo.h>

const bool HAS_SWIVEL = true;           // false for design B (no swivel servo)
const int PIN_YAW = 8, PIN_LIFT = 9, PIN_GRIP = 10;

// ---- calibrate with the arm assembled ----
const float SERVO_RANGE_DEG = 270.0;   // RDS3225 270 deg version (use 180.0 for the 180 deg one)
const int US_MIN = 500, US_MAX = 2500;
const int YAW_CENTER_US = 1500, YAW_DIR = 1;     // arm straight ahead
const int LIFT_LEVEL_US = 1500, LIFT_DIR = 1;    // arm horizontal
const int GRIP_ZERO_US = 1500, GRIP_DIR = 1;     // jaws at the assembly position: fingertips 39.5 mm apart
const float YAW_RATIO = 2.0;                      // 40T ring / 20T pinion

// rack-and-pinion geometry (from cad/clamp_arm_v10.py)
// each jaw moves s mm along its rail; the 16T module-2 pinion has a 16 mm pitch radius,
// so the pinion turns s/16 rad. Fingertip gap = 39.5 + 2 s.
const float R_PITCH = 16.0, TIP_GAP0 = 39.5;
const float S_MIN = -21.5, S_MAX = 21.0;           // rail stops (tips 3.5 mm past touching .. 81.5 mm open)

Servo yawS, liftS, gripS;
float yawDeg = 0, liftDeg = 20, gapMm = 60;

float pinionDegForGap(float g) {                    // fingertip gap (mm) -> pinion angle (deg), linear
  float s = constrain((g - TIP_GAP0) / 2.0, S_MIN, S_MAX);
  return degrees(s / R_PITCH);
}
int toUs(int c, int dir, float deg) {
  return constrain((int)(c + dir * deg * (US_MAX - US_MIN) / SERVO_RANGE_DEG), US_MIN, US_MAX);
}
void writeAll() {
  if (HAS_SWIVEL) yawS.writeMicroseconds(toUs(YAW_CENTER_US, YAW_DIR, yawDeg * YAW_RATIO));
  liftS.writeMicroseconds(toUs(LIFT_LEVEL_US, LIFT_DIR, liftDeg));
  gripS.writeMicroseconds(toUs(GRIP_ZERO_US, GRIP_DIR, pinionDegForGap(gapMm)));
}
void moveTo(float y, float l, float g, float degPerSec = 60) {
  y = HAS_SWIVEL ? constrain(y, -67, 67) : 0; l = constrain(l, -45, 45); g = constrain(g, -3, 81);
  float y0 = yawDeg, l0 = liftDeg, g0 = gapMm;
  float span = max(max(fabs(y - y0), fabs(l - l0)), fabs(g - g0));
  int steps = max(1, (int)(span / degPerSec * 50));
  for (int i = 1; i <= steps; i++) {
    float f = (float)i / steps; f = f * f * (3 - 2 * f);
    yawDeg = y0 + (y - y0) * f; liftDeg = l0 + (l - l0) * f; gapMm = g0 + (g - g0) * f;
    writeAll(); delay(20);
  }
}

float contactMm = 63;   // last fingertip width where the skins touched (set by your vision loop)

void pick() {
  moveTo(0, 20, 81);
  moveTo(0, -35, 81, 45);
  moveTo(0, -35, contactMm - 2 * 2.0);   // 2 mm squeeze per pad
  delay(250);
  moveTo(0, 25, gapMm, 35);
}

void setup() {
  Serial.begin(115200);
  Serial.setTimeout(50);
  if (HAS_SWIVEL) yawS.attach(PIN_YAW, US_MIN, US_MAX);
  liftS.attach(PIN_LIFT, US_MIN, US_MAX);
  gripS.attach(PIN_GRIP, US_MIN, US_MAX);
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
    case 'P': pick(); break;
  }
}
