# Dune Hauler: electronics spec (plain text)

Project Clamp / Dune Hauler, CCQ graduation project. An RC rock crawler ("Wild Rider") with a 2-servo clamp arm on the
front deck and an electronics box on the rear deck. One ESP32 drives the arm servos and "presses" the car remote's
buttons through optocouplers, so a PS4 controller runs both the car and the arm.

- Last updated: 2026-12-06 (box design v3, firmware 4.1.0).
- Source of truth for every size: `docs/dimensions.yaml`. If this file and the YAML disagree, the YAML wins.
- Status words used below: **measured** (calipers or meter), **repo** (from board drawings), **derived** (worked out),
  **assumed** (a guess, check it), **to confirm** (open question).
- Units: mm, V, A unless written otherwise.

---

## 1. Electronics stack (bill of materials)

| # | Part | Exact type | Role | Status |
|---|---|---|---|---|
| 1 | Battery | Duratrax DTXC2192 NiMH, 6 cells, 7.2 V nominal (about 8.4 V full, about 6 V flat), 1600 mAh | One pack for the car and the box. Stays in the car's battery compartment | measured |
| 2 | Fuse F1 | T5A 5x20 mm in an inline holder (the circuit page suggests 4 A slow-blow) | First part on the box lead | assumed |
| 3 | Box switch | Mini toggle, 6 mm bushing, on the box's left wall | Switches the box only; the car keeps its own switch | assumed, not bought |
| 4 | Buck converter | LM2596 module (HW-411 style), set to 5.0 V | 7.2 V to 5 V for the ESP32 and the servos | measured |
| 5 | C1 | 1000 uF, 16 V or more, electrolytic | Across the 5 V servo rail at the PCA9685 V+ terminal | assumed |
| 6 | Microcontroller | ESP32 DevKit V1, ESP-WROOM-32D, 30 pins, USB-C (classic ESP32, not C3: PS4 needs classic Bluetooth) | Runs the firmware, Wi-Fi web app, PS4 Bluetooth | measured |
| 7 | Servo driver | PCA9685 16-channel board (Adafruit 815 layout, Voltaat clone), I2C address 0x40 | Drives 2 servos and the 4 opto LEDs | repo |
| 8 | Servos x2 | DSServo RDS3225 / DS3225, 270 deg, metal disc horns | Lift (arm) and grip (crab claws) | repo |
| 9 | Optocouplers U1-U4 | PC817-type, 4-pin | Act as the car remote's 4 buttons | assumed part no. |
| 10 | Resistors R1-R4 | 330 ohm, 1/4 W (in sockets, so they can be swapped) | One per opto LED | to confirm value |
| 11 | R5 (optional) | 2.2 kohm | OE pull-up, only if the OE line is wired | optional |
| 12 | Car remote PCB | The car's own remote board, marked XX326T, taken out of its shell | Sends the car's radio commands | measured |
| 13 | IMU | GY-521 MPU-6050, I2C address 0x68 | Future sensor, fitted where it can be seen | planned |
| 14 | Hub board | 9 x 7 cm perfboard, ESP32 in soldered female headers | Everything plugs into it; no wire soldered to a module | assumed |
| 15 | Opto board (bench test) | Mini red solderless breadboard, 170-point size | Where the 4 optos were tested | measured |
| 16 | Remote link | 6-pin: GND, 3V3, BTN R, BTN L, BTN F, BTN B (Dupont now, JST-XH planned) | Lets the remote unplug and go back in its shell | measured |
| 17 | Wiring | 18 AWG battery and car leads; 20 AWG 5 V servo line; thin wire or rainbow Dupont ribbons for signals; 2 lever splitters | | assumed |
| 18 | Enclosure | One clear honeycomb box, Bambu PETG Translucent, on a saddle base zip-tied round the chassis | Showcase box | v3 printed |

Possible upgrade: a 5 A 5 V buck (Pololu D24V50F5 or XL4015) if the ESP32 resets when both servos strain. The box has a
68 x 46 x 28 mm buck bay for this.

---

## 2. Electrical diagram (text)

```
                          Duratrax 7.2 V NiMH pack (in the car)
                                 (+)            (-)
                                  |              |
             +--------------------+              +----------------------------- GND (common)
             |                    |
     car's own switch       F1 fuse (T5A)
             |                    |
        car motors /        box switch (on box left wall)
        car electronics           |
                            LM2596 buck  IN+ ......... IN- -> GND
                            set to 5.0 V
                                  | OUT+ (5 V)          OUT- -> GND
                    +-------------+-------------------+
                    |                                 |
               ESP32 VIN                     PCA9685 V+ screw terminal  (servo power)
                    |                          + C1 1000 uF across V+ / GND
            ESP32 makes 3.3 V                         |
                    |                           servo headers (GND / V+ / PWM)
   ESP32 3V3 -------+-----> PCA9685 VCC (logic)          ch 1  -> LIFT servo
                    |                                    ch 2  -> GRIP servo
                    +-----> car remote + (via PCA9685 side-header VCC)
                    +-----> MPU-6050 VCC (planned)
                    +-----> R5 2.2k -> PCA9685 OE (optional)

   ESP32 GPIO21 (SDA) ----> PCA9685 SDA ----> MPU-6050 SDA
   ESP32 GPIO22 (SCL) ----> PCA9685 SCL ----> MPU-6050 SCL
   ESP32 GPIO23 ----------> PCA9685 OE   (optional, not wired)

   One opto channel (same for all four):

   PCA9685 ch N PWM pin --[R 330 ohm]--> opto pin 1 (anode, dot)
                                         opto pin 2 (cathode) ----------> GND
                                         opto pin 4 (collector) --------> remote button pad at ~3 V
                                         opto pin 3 (emitter) ----------> remote button pad at 0 V (GND)

   N = 3 RIGHT, 4 LEFT, 5 FRONT, 6 BACK
```

Grounds: battery -, car lead -, buck IN- and OUT-, C1 -, ESP32 GND, PCA9685 GND, all opto pin 2 and pin 3, remote -,
MPU-6050 GND and AD0 all meet in one common ground.

Never connect the remote or the 3.3 V logic to V+ (that is 5 V servo power).

---

## 3. Net list (every connection)

| Net | From | To |
|---|---|---|
| VBAT | Battery + | Car switch (car lead) and F1 fuse (box lead) |
| VSW | Box switch out | Buck IN+ |
| +5V | Buck OUT+ | ESP32 VIN, PCA9685 V+ screw terminal, C1 + |
| +3V3 | ESP32 3V3 | PCA9685 VCC (both headers are joined on the board), remote +, MPU-6050 VCC, R5 (optional) |
| GND | Battery - | Everything listed under "Grounds" above |
| SDA | ESP32 GPIO21 | PCA9685 SDA, MPU-6050 SDA |
| SCL | ESP32 GPIO22 | PCA9685 SCL, MPU-6050 SCL |
| OE (optional) | ESP32 GPIO23 | PCA9685 OE, with R5 2.2 kohm from OE to 3V3. App: Driver > OE pin = 23 |
| LED R / L / F / B | PCA9685 ch 3 / 4 / 5 / 6 PWM pin | R1-R4 330 ohm, then opto pin 1 |
| BTN R / L / F / B | Opto pin 4 | Right / left / front / back button pad at about 3 V (pin 3 to the 0 V pad) |
| Servo lift | PCA9685 ch 1 header | Lift servo (brown/black GND, red V+, orange/yellow signal) |
| Servo grip | PCA9685 ch 2 header | Grip servo |

## 4. Channel map

The app counts from 1; the numbers printed on the PCA9685 start at 0.

| PCA9685 board ch | App label | Use | PS4 button | App mode |
|---|---|---|---|---|
| 0 | CH1 | empty | | |
| 1 | CH2 | Lift servo (Reverse on) | left stick | Servo |
| 2 | CH3 | Grip servo (Reverse on) | L2 / R2, D-pad left / right | Servo |
| 3 | CH4 | Opto: car RIGHT | Circle | Relay / on-off switch (Digital) |
| 4 | CH5 | Opto: car LEFT | Square | Relay / on-off switch (Digital) |
| 5 | CH6 | Opto: car FRONT | Triangle | Relay / on-off switch (Digital) |
| 6 | CH7 | Opto: car BACK | L3 | Relay / on-off switch (Digital) |

The opto channels must be Digital. In Servo mode the pin sends 50 Hz pulses and the button flickers.
Firmware: 4.1.0, branch [`esp32-control`](https://github.com/Pepper0niii/Dune-Hauler/tree/esp32-control) (hold to drive, opposite directions locked).

---

## 5. Electrical measurements and ratings

### Measured

| Item | Value | Notes |
|---|---|---|
| Battery | 7.2 V nominal, 1600 mAh, NiMH 6 cells | label |
| Buck output | 5.0 V | set and measured |
| Remote supply | 3.3 V from ESP32 3V3 (was 2 x AA, 3.2-3.3 V) | |
| Remote current, idle | about 80 uA at power-on, settles at 70-78 uA | FNIRSI 2C53P in series |
| Remote current, per button press | 19-60 uA (first meter) | |
| Remote current, peak | 97 uA (meter MAX 94-97 uA, heavy-pressing test) | |
| Opto + ESP32 + remote test | worked flawlessly (2026-12-03) | on the mini breadboard |

### Calculated

| Item | Working | Result |
|---|---|---|
| Opto LED current | (3.3 V - 1.2 V) / (330 + 220 ohm on the PCA9685 board) | about 3.8 mA (PC817 max 50 mA) |
| Opto output | PC817 CTR at least 50 % of 3.8 mA | about 1.9 mA, against the remote's 19-97 uA: plenty |
| 3.3 V rail load | ESP32 about 250 mA + PCA9685 logic about 10 mA + optos up to 7.6 mA (2 pressed) + remote 0.1 mA | about 270 mA of the ESP32 regulator's about 800 mA |
| 5 V rail, worst case | two DS3225 stalling at 5 V, about 2 x 2.2 A | about 4.4 A. LM2596 gives about 3 A (2 A without heatsink) |
| Battery current into the buck | 5 V x 3 A / (0.85 x 6.5-7.2 V) | about 2.5-2.7 A, so a 4-5 A slow-blow fuse |
| Buck headroom | LM2596 needs about 6.5 V in | a flat pack (about 6 V) runs short; do timed runs on a fresh pack |

### Ratings to respect

- Box switch: if it ever carries the car current too, it needs 10 A DC or more (many 6 mm mini toggles are only 3-6 A).
- Car branch fuse (if added): about 10 A.
- 5 V servo trace on a PCB: 2.5 mm or wider, 1 oz copper.
- Servos are rated 6.0-6.8 V; at 5 V they give less torque.

---

## 6. Physical measurements

### Car deck (frame: x = 0 at the deck's rear edge, + toward the arm; y = 0 on the centre line, + to the car's left; z = 0 on the deck)

| Item | Value | Status |
|---|---|---|
| Free deck behind the arm base | 135.0 long x 91.5 wide | measured |
| Battery-lid bump | 78 long x 62 wide x 11.5 high, starts 25.5 from the rear edge, centred | measured |
| Round speaker bump | dia 32 x 7.5 high, centre about x 114, y -4 | derived |
| Rear tire gap (inside faces) | 150 | measured |
| Deck screw holes | not usable: mount with zip ties round the chassis | measured |
| Battery lead hole in the body | bottom left; exact position and size open | to confirm |

### Components

| Part | L x W x H | Holes / notes | Status |
|---|---|---|---|
| Battery pack | 90 x 33.5 x 17.3 | leads leave one short end | measured |
| Car remote PCB | 71.9 x 26, 9 high max (6 above board, 3 below) | 2 holes dia 2.25 (M2) at (10.0, 4.8) and (23.1, 36.2) from the K3 corner; LED sticks out 10 and slide switch 9 off one long edge | measured / derived |
| ESP32 DevKit V1 | 51.8 x 28.5, PCB 1.6, USB-C sticks out 1.5 | 15 pins a side, rows 25.4 apart, sits in 8.5 mm female headers | repo / measured |
| PCA9685 | 62.23 x 25.40; tallest part 12 (capacitor); 14 with a servo plug | 4 holes dia 2.5 at (3.175, +/-9.525) and (59.055, +/-9.525) | repo |
| LM2596 buck | 44 x 21.2 x 13.2 | 2 holes dia 3.0 at (6.53, 8.37) and (36.42, -8.22) from the IN end | measured / repo |
| MPU-6050 (GY-521) | about 21 x 16 | | assumed |
| Mini breadboard | 45.7 x 34.3 x 9.4, plus about 10 for parts on top | | derived |
| Hub perfboard | 90 x 70 x 1.6 | held by corner ledges and 2 clamp dogs (board holes not used) | assumed |

### Box v3 (frame: x = 0 at the box centre, + toward the arm; y + to the car's left; z = 0 under the floor)

| Item | Value |
|---|---|
| Box outside | 132.0 x 91.5 x 53.0, walls 2.0 |
| Lid | 2.4 plate + 6 mm skirt = 8.4; servo window over the PCA9685 |
| Saddle base | 132 x 113.5, clears the bump by 2 mm, top 16.5 above the deck |
| Total height | 77.9 above the deck |
| Floor | hub board at the rear (underside 6 above the floor), PCA9685 at the front on 4 posts, 11.5 mm wiring channel along the left wall |
| Shelf (z 37) | buck on a swappable plate, remote on a press-in carrier, 1 x 6 remote dock, 2 lever splitters |
| Wall holes | USB-C 12 x 7 (rear wall); switch dia 6.4 (left wall, x -32); battery lead 14 x 10 (left wall low, x -40) |
| Screws | all 4 mm long: M3 x 4 (10), M2.5 x 4 (10), M2 x 4-6 (2) |
| Inserts | M3 OD5 x 4 (10), M2.5 OD4 x 4 (8) |
| Fits (P1S) | M3 clear 3.4, M3 insert hole 4.9, M2.5 insert hole 3.9, M3 nut 5.6, M2 pilot 1.7, M2.5 pilot 2.1 |

---

## 7. Open items

1. Battery plug type on the pack and the car side.
2. Opto resistor value: 330 ohm read "I think"; check the colour bands.
3. Which pad of each remote button is about 3 V (opto pin 4) and which is 0 V (pin 3) in the final soldered version.
4. Box switch not bought yet; check its current rating.
5. Battery lead hole: exact position and diameter.
6. Whether to wire the optional OE line (GPIO23 + 2.2 kohm).
7. PETG fit coupon results for v3.

## 8. Related files

- `docs/dimensions.yaml`: every size, with its source.
- `docs/full-circuit-2026-12-02.png` / `.html`: the drawn circuit.
- `docs/opto-wiring-2026-12-01.png` / `.html`: breadboard-style opto wiring.
- `print/v4-base/README.md` and `ASSEMBLY-GUIDE.md`: print and assembly guide.
- `docs/WIRING.md` and `docs/CLAMP.md` on the [`esp32-control`](https://github.com/Pepper0niii/Dune-Hauler/tree/esp32-control) branch: firmware wiring guide and arm channel page.
