// Project Clamp - servo control for the lift arm and the geared gripper.
// Board: any Arduino / ESP32 with the Servo (or ESP32Servo) library.
// Power the servos from a 6.0-6.8 V BEC (>= 5 A), NOT from the board's 5 V pin.
// Tie the BEC ground to the board ground.
//
// Serial commands (115200 baud):  u = up, d = down, o = open, c = close, p = run a pick cycle

#include <Servo.h>

const int PIN_LIFT = 9;
const int PIN_GRIP = 10;

// ---- calibrate these with the arm assembled ----
// RDS3225 comes in 180 and 270 degree versions. Set the one you have.
const float SERVO_RANGE_DEG = 270.0;   // or 180.0
const int   US_MIN = 500, US_MAX = 2500;
const int   LIFT_LEVEL_US  = 1500;     // pulse that makes the arm horizontal
const int   LIFT_DIR       = 1;        // flip to -1 if "up" moves down
const int   GRIP_CLOSED_US = 1500;     // jaws just touching a 66 mm bottle (horn fitted here)
const int   GRIP_DIR       = 1;        // flip to -1 if "open" closes
const float SQUEEZE_DEG    = 3.0;      // extra close past contact. Keep it small: 25 kg*cm crushes bottles

const float ARM_MIN = -45, ARM_MAX = 45, OPEN_DEG = 35;

Servo lift, grip;
float armDeg = 20, jawDeg = OPEN_DEG;   // current positions (arm angle, jaw opening)

int degToUs(int centerUs, int dir, float deg) {
  float usPerDeg = (US_MAX - US_MIN) / SERVO_RANGE_DEG;
  return constrain((int)(centerUs + dir * deg * usPerDeg), US_MIN, US_MAX);
}

void writeAll() {
  lift.writeMicroseconds(degToUs(LIFT_LEVEL_US, LIFT_DIR, armDeg));
  grip.writeMicroseconds(degToUs(GRIP_CLOSED_US, GRIP_DIR, jawDeg));
}

// smooth move: both axes ramp together, degPerSec limits speed (bottle sloshing / gear load)
void moveTo(float arm, float jaw, float degPerSec = 60) {
  arm = constrain(arm, ARM_MIN, ARM_MAX);
  jaw = constrain(jaw, -SQUEEZE_DEG, OPEN_DEG);
  float a0 = armDeg, j0 = jawDeg;
  float span = max(fabs(arm - a0), fabs(jaw - j0));
  int steps = max(1, (int)(span / degPerSec * 50));   // 50 Hz updates
  for (int i = 1; i <= steps; i++) {
    float f = (float)i / steps;
    f = f * f * (3 - 2 * f);                          // ease in/out
    armDeg = a0 + (arm - a0) * f;
    jawDeg = j0 + (jaw - j0) * f;
    writeAll();
    delay(20);
  }
}

void pickCycle() {
  moveTo(20, OPEN_DEG);       // carry height, open
  moveTo(-35, OPEN_DEG, 45);  // lower around the bottle
  moveTo(-35, -SQUEEZE_DEG);  // close
  delay(250);
  moveTo(30, -SQUEEZE_DEG, 35);  // lift slowly with the load
}

void setup() {
  Serial.begin(115200);
  lift.attach(PIN_LIFT, US_MIN, US_MAX);
  grip.attach(PIN_GRIP, US_MIN, US_MAX);
  writeAll();
}

void loop() {
  if (!Serial.available()) return;
  switch (Serial.read()) {
    case 'u': moveTo(armDeg + 10, jawDeg); break;
    case 'd': moveTo(armDeg - 10, jawDeg); break;
    case 'o': moveTo(armDeg, OPEN_DEG); break;
    case 'c': moveTo(armDeg, -SQUEEZE_DEG); break;
    case 'p': pickCycle(); break;
  }
}
