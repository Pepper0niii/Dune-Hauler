# Dune Hauler – Electronics

**How the arm and the car are wired so that one ESP32 and one PS4 controller drive everything.** The ESP32 talks to a
PCA9685 servo driver; two of its channels move the arm's servos, four more light four optocouplers that "press" the
buttons of the car's own remote PCB. One 7.2 V battery and one switch power the whole vehicle.

> **Download this branch:** [electronics.zip](https://github.com/Pepper0niii/Dune-Hauler/archive/refs/heads/electronics.zip)
> · Project overview, final report and videos: [`main`](https://github.com/Pepper0niii/Dune-Hauler)
> · Arm: [`clamp-arm`](https://github.com/Pepper0niii/Dune-Hauler/tree/clamp-arm)
> · Firmware: [`esp32-control`](https://github.com/Pepper0niii/Dune-Hauler/tree/esp32-control)

<p align="center">
  <img src="docs/images/electronics-on-car-top.jpg" height="320" alt="Electronics base on the car, from above">
  <img src="docs/images/electronics-closeup.jpg" height="320" alt="Remote PCB, optocoupler breadboard, ESP32, buck and PCA9685">
</p>

## What is in this branch

| Path | Contents |
|---|---|
| [`docs/images/electrical-diagram.jpg`](docs/images/electrical-diagram.jpg) | **Full electrical diagram** of the finished car |
| [`docs/full-circuit-2026-12-02.png`](docs/full-circuit-2026-12-02.png) / [`.html`](docs/full-circuit-2026-12-02.html) | Circuit drawing with net list, parts and calculations (open the .html in a browser) |
| [`docs/opto-wiring-2026-12-01.png`](docs/opto-wiring-2026-12-01.png) / [`.html`](docs/opto-wiring-2026-12-01.html) | Breadboard view of the four optocouplers between the PCA9685 and the remote (tap a button in the .html to follow its path) |
| [`docs/ELECTRONICS-SPEC.md`](docs/ELECTRONICS-SPEC.md) | Parts, net list, channel map, measurements and calculations in plain text |
| [`ASSEMBLY-GUIDE.md`](ASSEMBLY-GUIDE.md) | Step-by-step build of the printed electronics base |
| [`print/`](print/) | **Print files** (STL + STEP) for the electronics base, PETG on a Bambu Lab P1S |
| [`viewer/`](viewer/) | Animated 3D assembly guide and a 3D model viewer: download and open `index.html` / `assembly-guide.html` in a browser |
| [`cad-source/`](cad-source/) | Python (CadQuery) scripts that generate and check the base |

## Block diagram

```mermaid
flowchart LR
    B["Duratrax 7.2 V NiMH<br/>1600 mAh"] --> SW["Power switch"]
    SW --> CAR["Car board<br/>(drive + steering motors)"]
    SW --> BUCK["LM2596 buck<br/>set to 5.0 V"]
    BUCK -- "5 V" --> ESP["ESP32-WROOM-32"]
    BUCK -- "5 V servo power" --> PCA["PCA9685<br/>16-ch PWM, 0x40"]
    ESP -- "I2C: GPIO21 SDA, GPIO22 SCL" --> PCA
    ESP -- "3.3 V" --> REM["Car remote PCB<br/>XX-326T"]
    PCA -- "out 1" --> L["Lift servo<br/>RDS3225"]
    PCA -- "out 2" --> G["Grip servo<br/>RDS3225"]
    PCA -- "out 3-6, 330 Ω" --> OPTO["4 × PC817<br/>optocouplers"]
    OPTO -- "close the button pads" --> REM
    REM -. "2.4 GHz radio" .-> CAR
    PS4["PS4 DualShock 4"] -. "Bluetooth" .-> ESP
    PHONE["Phone"] -. "Wi-Fi 192.168.4.1" .-> ESP
```

![Electrical diagram](docs/images/electrical-diagram.jpg)

## Connections

| Net | Connection |
|---|---|
| Battery | Duratrax 7.2 V NiMH + → **one power switch** → car board + and buck converter IN+ (one switch turns the whole vehicle off) |
| +5 V | Buck OUT+ (set to 5.0 V **before** connecting anything) → ESP32 VIN and PCA9685 V+ screw terminal (servo power) |
| +3.3 V | ESP32 3V3 → PCA9685 VCC (logic) → car remote PCB + |
| GND | **One common ground**: battery −, car board −, buck, ESP32, PCA9685, optocouplers and remote − |
| I2C | ESP32 GPIO21 → SDA, GPIO22 → SCL; PCA9685 at address 0x40 |
| Servos | Lift servo on output 1, grip servo on output 2 (app CH2 and CH3) |
| Optocoupler inputs | PCA9685 outputs 3 / 4 / 5 / 6 (app CH4–CH7) → 330 Ω resistors R1–R4 → PC817 pin 1 (anode); pin 2 (cathode) to GND |
| Optocoupler outputs | Pin 4 (collector) → the right / left / front / back button pad that sits at about 3 V; pin 3 (emitter) → the 0 V pad |
| Optional | ESP32 GPIO23 → PCA9685 OE with 2.2 kΩ pull-up (output-enable line); MPU-6050 on the same I2C bus (planned) |

### Car functions switched by the optocouplers

The car's transmitter (board XX-326T) has no potentiometers: the steering wheel and the trigger only press four
push-switches (K1–K4). So each car function is simply on or off, and an optocoupler across a switch can press it.

| App channel | PCA9685 output | Optocoupler | Remote button | Car function |
|---|---|---|---|---|
| CH4 | 3 | U1 | Right (K3/K4 rocker) | Steer right, full lock |
| CH5 | 4 | U2 | Left | Steer left, full lock |
| CH6 | 5 | U3 | Front (K1/K2 trigger) | Drive forward, full throttle |
| CH7 | 6 | U4 | Back | Drive backward, full throttle |

When a channel is fully on, about **3.8 mA** flows through the optocoupler LED ((3.3 V − 1.2 V) / (330 Ω + the
PCA9685's 220 Ω)). With a CTR of at least 50 % the output can pass about 1.9 mA, while the remote's button needs less
than 0.1 mA. The remote PCB draws only 70–97 µA, so the ESP32's 3.3 V regulator powers it easily (no more AA cells).

![Transmitter teardown](docs/images/transmitter-teardown.jpg)

## Parts list

| # | Part | Qty | Notes |
|---|---|---|---|
| 1 | ESP32 dev board (ESP-WROOM-32, classic ESP32) | 1 | Not an ESP32-C3/S3: the PS4 controller needs classic Bluetooth |
| 2 | PCA9685 16-channel PWM servo driver | 1 | I2C address 0x40 |
| 3 | LM2596 buck converter module, 3 A | 1 | Set to 5.0 V with a meter first |
| 4 | DSServo RDS3225 digital servo, 25 kg·cm, 270° | 2 | Lift and grip |
| 5 | PC817 optocoupler | 4 | One per remote button |
| 6 | 330 Ω resistor, ¼ W | 4 | One per optocoupler LED |
| 7 | Duratrax DTXC2192 7.2 V NiMH, 1600 mAh | 1 | Powers the car and the electronics (a 3S LiPo + buck was used during testing) |
| 8 | Mini toggle switch | 1 | Must carry the car current too: 10 A DC rating |
| 9 | 1000 µF / 16 V electrolytic capacitor | 1 | Across PCA9685 V+ and GND |
| 10 | 2 × 170-point mini breadboards | 2 | ESP32 and optocouplers, on the printed breadboard plate |
| 11 | Dupont jumper wires (rainbow ribbon), servo extensions, M3 ring lugs | – | |
| 12 | Heat-set inserts M3 (5 mm OD × 4) and M2.5 (4 mm OD × 4), M3 / M2.5 × 4 screws | – | Electronics base |
| 13 | PS4 DualShock 4 controller | 1 | |
| 14 | Recommended: inline 5 × 20 mm fuse holder + 4–5 A slow-blow fuse | 1 | **Not fitted on our car**, see Safety |

ESP32, PCA9685, buck converter, optocouplers and hardware are available from Voltaat (Doha).

## Build it

1. **Set the buck converter to 5.0 V** with a multimeter before anything is connected to its output.
2. **Print the electronics base** in PETG (we used Bambu PETG Translucent, P1S):
   - Option A, one piece: [`print/v4-base/base.stl`](print/v4-base/) + 3 hub clamp dogs (`hub_clamp_1..3.stl`),
     fixed to the chassis with 2 zip ties through the rail tunnels. The sculpted `cover.stl` is optional.
   - Option B: the same tray ([`print/v4-tray-on-v3-base/`](print/v4-tray-on-v3-base/)) bolted onto a lower saddle
     base (`v3-base/base.stl`) that clears the battery-lid bump.
   - [`print/breadboard-plate/`](print/breadboard-plate/): carries the two mini breadboards (ESP32 + optocouplers).
   - Optional first: [`print/petg_fit_coupon.stl`](print/) to check insert and screw fits.
3. **Press the heat-set inserts**, mount the PCA9685 on its pegs, the buck on its pegs and the remote PCB on its posts.
4. **Solder the remote PCB:** take the board out of the car's remote and solder two wires across each of the four
   buttons (identify the ~3 V pad and the 0 V pad with a meter), plus + and − for its supply. The remote's own power
   switch stays on.
5. **Breadboard the optocouplers:** PCA9685 output → 330 Ω → PC817 pin 1; pin 2 → GND; pin 4 → button's 3 V pad; pin 3
   → button's 0 V pad. Test each channel with the app's on/off switch before closing anything up.
6. **Power:** battery → switch → car board and buck IN; buck OUT → ESP32 VIN and PCA9685 V+; ESP32 3V3 → PCA9685 VCC
   and remote +; tie every ground together.
7. **Plug the servos** into PCA9685 outputs 1 (lift) and 2 (grip). Use the header pins, not permanent wiring, so the
   arm can be removed.
8. **Flash the firmware** and set up the channels: [`esp32-control`](https://github.com/Pepper0niii/Dune-Hauler/tree/esp32-control#using-it-on-dune-hauler).
9. Tidy the wiring with zip ties and test on a stand (wheels off the ground) before driving.

Full build with every step and part position: [ASSEMBLY-GUIDE.md](ASSEMBLY-GUIDE.md).

![Single-controller wiring before the base was printed](docs/images/single-controller-wiring.jpg)

## Safety

- **Never power the servos from the ESP32 or its USB port.** A moving servo pulls the rail down and resets the board.
- **Fuse:** our finished circuit has **no fuse**. If you build it, put a 4–5 A slow-blow fuse on the electronics lead
  (and about 10 A on the car branch) right at the battery. Two stalled RDS3225 servos can pull over 4 A at 5 V.
- The power switch carries the car motors' current: use a switch rated 10 A DC or more.
- The LM2596 needs about 6.5 V in; a nearly flat 7.2 V NiMH pack makes the 5 V rail sag. Run on a fresh pack.
- E-STOP (PS button) and a lost controller release all four car channels and the servos. Test this on a stand.
- Do not leave the grip servo squeezing a bottle: it overheats and softens PLA.

## Authors

Mohammed Ali Alahmad and Mubarak Al Kuwari, Mechanical Engineering Technology, Community College of Qatar (Fall 2026),
supervised by Dr. Faysal Fayez Eliyan. Licence: see [LICENSE](LICENSE).
