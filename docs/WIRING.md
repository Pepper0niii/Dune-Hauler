# Wiring and power

![Wiring diagram](img/wiring.svg)

## Connections

| ESP32 | PCA9685 | Wire colour (suggestion) |
|---|---|---|
| `3V3` | `VCC` | red |
| `GND` | `GND` | black |
| `GPIO21` | `SDA` | green |
| `GPIO22` | `SCL` | yellow |

- The PCA9685's `OE` (output enable) pin can stay unconnected. The app can use it as an extra hardware cut-off:
  see *Driver > Output stage / OE pin*.
- The I2C address is `0x40` unless you bridged address jumpers (A0-A5) on the board. If yours differs, change it in
  *Driver > I2C*.
- The I2C pins are the defaults and can be changed in the app (*Driver > I2C*) if your wiring differs.

## Couplers (4.0, held to press since 4.1)

The four couplers (right, left, front, back) sit on free PCA9685 channels: by default **CH4, CH5, CH6, CH7** in the app,
which are the board pins printed **3, 4, 5, 6** (the app counts from 1, the board from 0). Change the channel of each on
the controller page (card *Couplers*) if you use other pins.

**Optocouplers on the car remote (the Project Clamp setup):**

| Car button | Pad button (hold) | App channel | PCA9685 pin |
|---|---|---|---|
| Right | Circle | CH4 | 3 |
| Left | Square | CH5 | 4 |
| Front | Triangle | CH6 | 5 |
| Back | L3 | CH7 | 6 |

- Opto pin 1 (anode, dot) -> the channel's **signal** pin; pin 2 -> series resistor -> PCA9685 **GND** (already shared
  with the ESP32). The V+ pin is not used.
- Opto pins 4 (collector) and 3 (emitter) across the remote's button pads, collector on the pad with the higher voltage.
  Do **not** join the remote's ground to the ESP32's ground: the opto keeps them apart.
- Set each of these channels to the *Relay / on-off switch* preset (mode *Digital*). In servo mode the pin sends 50 Hz
  pulses and the button flickers.
- No pull-ups are needed: PCA9685 outputs are push-pull and start LOW at power-up.
- Optional: the PCA9685 keeps its last state while the ESP32 resets. To force every output off then, wire **OE** to a
  free GPIO (e.g. GPIO23) with a **2.2 k pull-up to 3V3** (stronger than the board's usual 10 k pull-down on OE), and
  set *Driver > OE pin* to that GPIO.

**Servos that push the buttons instead:** wire like any other servo (signal, +V from the servo supply, GND) and
calibrate each channel: min = resting, max = pressing.

## Servo power

- Connect a **separate 5-6 V supply** to the PCA9685's `V+` and `GND` screw terminals. Pick one that can deliver the
  combined stall current of all servos that move at once: a small servo draws 0.5-1 A, a large one 2-3 A.
- **Never** feed servo power from the ESP32's 3V3 pin or from USB. A moving servo can pull the 3.3 V rail down and
  reset the board, or burn a USB port.
- The servo supply's ground must meet the ESP32's ground. Wiring `GND` to the PCA9685 as above already does this.
- Each servo plugs into a 3-pin header: dark wire (brown / black) = `GND`, red = `V+`, orange / yellow / white =
  signal (`PWM`). Plugging it in backwards will not work and can damage the servo, so look at the labels printed
  beside the headers on your particular board before you plug anything in.
- Large electrolytic capacitor (470-1000 uF) across `V+` and `GND` on the board is a good idea with several servos.
  Many boards already have one fitted.

## Before first power-up

1. Servo supply **off**, nothing attached to the servo headers yet.
2. Plug the ESP32 into USB, join the Wi-Fi, open the app, confirm the Driver tab sees the PCA9685.
3. Turn the servo supply on. Attach one servo to channel 0.
4. Switch that channel ON, then **OUTPUT** on, and move the slider a little.
5. If a servo buzzes or hits its end stop, set a safer **min / max** for that channel in its Settings before going on.

Everything in the app starts **OFF** after every power-up on purpose. Servos do not jump when the board boots.

## Other loads

The PCA9685 is a PWM source only. LEDs need a resistor or driver, motors and relays need a driver stage or a relay
board, and ESCs need their own battery. Use the channel *Mode* setting (servo / PWM % / digital) that matches the load.
