# Dune Hauler electronics base v4: assembly guide

> **Final build note:** in the finished car the 9 × 7 cm hub perfboard was replaced by **two mini breadboards on a
> printed plate of the same outline** ([`print/breadboard-plate/`](print/breadboard-plate/)): one breadboard carries the
> ESP32, the other the four optocouplers and the remote wires. Everything else below is as built.

For print files v4. The animated version of this guide is `viewer/assembly-guide.html`: download it and open it in
a browser. It plays both base options; pick yours with the switch at the top.

Everything sits flat on one floor this time, so the build is shorter than v3: no shelf, no lid, no box walls. The order
still follows the same rule: inserts first, the hub tested on the bench before it goes in, the buck set to 5 V before
anything is connected to it, and the car last. Allow one afternoon, less if the hub is already soldered.

## Which base are you building on?

| Option | Printed part | How it holds on the car |
| --- | --- | --- |
| **A. One-piece base** (`print/v4-base/base.stl`) | Floor, rim, mounts, power block and rails in one part | Its rails stand on the deck strips; 2 zip ties through the tunnels in the rails, round the chassis |
| **B. Tray on your v3 base** (`print/v4-tray-on-v3-base/tray_on_v3_base.stl`) | The same tray without rails | Four M3 × 4 up through your printed v3 base into inserts under the tray; the v3 base is tied to the car as before |

Every stage below is the same for both, except where a step is marked **A only** or **B only**.

## Before you start

### Printed parts

| Part | Qty | What it does |
| --- | --- | --- |
| Base (A) or tray (B) | 1 | Floor with the wire grooves, hub pads, PCA9685 pegs, buck pegs, remote posts, dock, fuse tie bars, switch bridge, power block, 4 mm rim |
| Hub clamp dogs | 3 | Hold the hub board down (2 on its left edge, 1 at its front-right corner) |
| Your v3 base (B only) | 1 | Already printed: the saddle with rails |
| Fit coupon (`print/petg_fit_coupon.stl`) | 1 | Only if you haven't printed it in PETG yet |
| Cover (A only, optional) | 1 | Sits on the rim on 4 pins |

### Hardware

| Item | Qty | Goes into |
| --- | --- | --- |
| M3 heat-set insert, 5 mm × 4 | 3 (+4 for B) | Hub clamp posts 3; **B only:** 4 under the tray |
| M2.5 heat-set insert, 4 mm × 4 | 6 | PCA9685 pegs 4, buck pegs 2 |
| M3 × 4 pan head | 3 (+4 for B) | Hub clamp dogs 3; **B only:** v3 base to tray 4 |
| M2.5 × 4 pan head | 6 | PCA9685 4, buck 2 |
| M2 × 4–6 self-tapping | 2 | Remote PCB onto its posts |
| M3 × 14 **hex-head** bolt | 2 | Power block posts |
| M3 nut | 4 | Power block: a lock nut and a clamp nut per post |
| M3 washer | 2 | Power block, under the clamp nuts |
| M3 ring terminals (lugs) | 4–6 | Power block: 1 feed lug per post (soldered), 1–2 output lugs per post |
| Small zip ties, 3.6 mm wide or less | 2 | Fuse holder, through its two tie bars |
| Zip ties 4.8 mm wide | 2 | Round the chassis (A: through the rail tunnels; B: the v3 base's slots, as before) |

### Electronics

Same parts as v3, except the two lever splitters, which the power block replaces.

| Item | Qty | Note |
| --- | --- | --- |
| Hub perfboard, 9 × 7 cm | 1 | Built exactly as in the [v3 guide](docs/ASSEMBLY-GUIDE-v3.md), Stage 3: ESP32 rows, MPU-6050, 4 optos + resistors, ports A–D, 5 V terminal |
| ESP32 DevKit, MPU-6050 (GY-521), 4 × PC817 + resistors | | Plug into the hub |
| PCA9685 servo driver | 1 | |
| LM2596 buck module | 1 | |
| Car remote PCB | 1 | With its six wires and male 6-pin plug |
| Mini toggle switch, 6 mm bushing | 1 | Hangs under its bridge, lever up |
| 5 × 20 mm fuse holder + T5A slow-blow fuse | 1 | |
| 1000 µF capacitor, 16 V or more | 1 | Across the PCA9685's V+ and GND |
| Rainbow Dupont ribbon, female–female | 3 strips | 4-wire (port A), 5-wire (port C), 6-wire (port D) |
| Silicone wire, red and black | about 50 cm each | 18 AWG for power, 22 AWG to the hub |
| Battery lead with your car connector | 1 | Comes up from the Duratrax pack |

### Tools

- Soldering iron with an insert tip, about 230–245 °C; solder, flux, heat-shrink
- Multimeter (continuity and DC volts)
- Small Phillips screwdrivers, a 5.5 mm nut driver or pliers, flush cutters, wire strippers, crimper for the ring lugs
- Small flat screwdriver for the buck's trim pot
- Hot glue gun, USB cable for the ESP32

### Safety

- Keep the battery unplugged until Stage 6 says to plug it in.
- Never connect the buck's output to anything until you have set and measured 5.0 V.
- Switch the box off before plugging in the USB cable to flash the ESP32.

## Stage 1: clean the print and check the fits

1. Let the print cool, then peel it off. **A only:** pull the tree supports out from under the floor, working in from
   the open front and rear ends and from the sides; then check that both zip-tie tunnels in the rails are clear.
2. Clean strings out of the grooves, the dock slot, the switch hole, the power-block pockets and the fuse tie-bar
   tunnels (push a small zip tie through each to check).
3. If you haven't printed the PETG fit coupon yet, do it now and test it as in the [v3 guide](docs/ASSEMBLY-GUIDE-v3.md), Stage 1. v4 uses the same
   fits: M3 insert hole 4.9, M2.5 insert hole 3.9, M2 pilot 1.7, dock slot 2.75, switch hole 6.4.
4. Dry-fit: the PCA9685 sits on its 4 pegs, the remote on its 2 posts, the buck on its 2 pegs, a 6-way Dupont housing in
   the dock, the switch bushing up through the bridge.

- [ ] Supports out (A), grooves, tunnels and pockets clear
- [ ] Fits checked, every part dry-fits

## Stage 2: heat-set inserts

All the inserts go in while the floor is empty.

| Where | Insert | Qty | From which side |
| --- | --- | --- | --- |
| Hub clamp posts: 2 by the hub's left edge, 1 at its front-right corner | M3 × 5 | 3 | From above |
| PCA9685 pegs (the 4 tall pegs at the front) | M2.5 × 4 | 4 | From above |
| Buck pegs (2 short pegs between the hub and the PCA9685) | M2.5 × 4 | 2 | From above |
| **B only:** the 4 holes under the tray | M3 × 5 | 4 | Turn the tray upside down on a flat board |

Technique as in v3: let the tip sink the insert slowly and straight until it is flush, flatten it with a cold steel
tool while the plastic is soft, 20 seconds between inserts. The PCA9685 pegs are tall and slim: support each one
with a finger from the side while you press.

- [ ] 3 hub clamp inserts, 4 PCA9685 inserts, 2 buck inserts (+4 underneath for B)
- [ ] Every insert takes a screw without spinning

## Stage 3: the hub, on the bench

Exactly the hub from the [v3 guide](docs/ASSEMBLY-GUIDE-v3.md), Stage 3: same layout (ESP32 USB-C to the rear edge, ports A–D along the front edge,
5 V terminal on the left edge), same links, same cold check, same bench test. If yours is already built and tested,
go straight on.

- [ ] Hub soldered, ports labelled, no shorts
- [ ] ESP32 flashes, MPU found at 0x68

## Stage 4: fixed parts onto the floor

Work from the edges inward. Battery unplugged, fuse out of its holder.

1. **B only, base under the tray:** take the v3 base off the car (cut its 2 zip ties) and set the tray on it,
   the 4 inserts over the v3 base's 4 holes. Four M3 × 4 up through the v3 base into the inserts. Snug, not tight.
   The tray's front edge lines up 3 mm behind where the arm base will be; it hangs past the v3 plate at the rear.
2. **Switch, under its bridge** (the small bridge in front of the buck):
   - Solder two 18 AWG red wires first, about 10 cm each: one on the **middle** tag (from the fuse), one on **one outer**
     tag (to the buck). Heat-shrink both.
   - From underneath the bridge, push the bushing up through the 6.4 mm hole. Nut and washer on top. Snug plus a quarter
     turn.
   - The lever points up. Decide which way is ON and mark it.
3. **Battery lead:** lay it in through the notch in the left rim, down into groove G1. Your car connector stays outside.
   Leave about 15 cm inside.
4. **Fuse holder:** lay it along the left rim on its two tie bars, over groove G1. A small zip tie through each bar's
   tunnel and round the holder. Solder the battery **red (+)** to the rear end and the switch's **middle-tag** wire to the
   front end. The battery **black (−)** stays loose for now. **Leave the fuse out.**
5. **Buck** onto its 2 short pegs: two M2.5 × 4. Its IN end points to the switch (toward the left rim), its OUT end
   toward the hub's front-right corner. Solder 18 AWG leads first: IN+ / IN− about 10 cm, OUT+ / OUT− about 12 cm;
   mark IN and OUT.
6. **Hub:** lay it on its 4 corner pads in the rear-right corner, USB-C at the rear rim. Fit the 3 clamp dogs (2 on its
   left edge, 1 over its front-right corner), one M3 × 4 each. Check a USB cable reaches the ESP32 over the rear rim.
7. **Remote** onto its 2 posts along the left rim: two M2 self-tapping screws. Its LED and slide switch overhang toward
   the middle; leave the slide switch on.
8. **PCA9685** onto its 4 tall pegs at the front: four M2.5 × 4. Servo pins face the front rim; the V+ screw terminal
   faces the buck.

- [ ] (B) Tray screwed onto the v3 base
- [ ] Switch under its bridge, wired, ON marked
- [ ] Battery lead in G1, fuse holder tied and wired, fuse still out
- [ ] Buck, hub (3 dogs), remote and PCA9685 screwed down

## Stage 5: the power block

The block in the rear-left corner has two posts: one **+5 V**, one **GND**. Mark them with a marker now. Each post is a
hex-head bolt pushed up from the open pocket underneath, so the feed is soldered and clamped once and never touched
again; the outgoing wires clamp on top.

You'll finish the posts in Stage 6, once the buck is set. For now just check that an M3 × 14 hex-head bolt slides up
through each hole and its head sits in the hex recess without spinning.

- [ ] Both bolts fit, + and − marked on the block

## Stage 6: power: set the buck to 5 V, then wire the 5 V side

### Input side (7.2 V)

1. Solder the switch's **outer-tag** wire to the buck's **IN+** lead. Heat-shrink.
2. Solder the battery **black (−)** to the buck's **IN−** lead. Ground is not switched or fused; that's intended.
3. Check before power: switch OFF; no steady beep across the battery connector's two pins; OUT+ and OUT− touch nothing.

### Set 5.0 V

4. T5A fuse into its holder, battery in, switch ON. Measure the buck input: 7.2–8.4 V.
5. Turn the trim pot until OUT+ / OUT− reads **5.0–5.1 V** (it can take 10+ turns). Switch OFF, battery out.

### The power block posts

6. Run the buck's OUT+ and OUT− along grooves G2, G3 and G4 to the block. Crimp and solder a ring lug on each.
7. For each post: put the lug on the bolt, push the bolt up from the pocket (head in its hex recess, lug clamped between
   the head and the roof), and run the **lock nut** down on top. OUT+ to the + post, OUT− to the − post.
8. **To the PCA9685:** 18–20 AWG red and black, lugs on the block ends, along G4 and G3 to the PCA9685's V+ / GND terminal
   (it sits on the rear edge, so the wires come up under the board).
9. **To the hub:** 22 AWG red and black, lugs on the block ends, along G4; they come up at the hub's left edge into its
   5 V terminal.
10. Stack the output lugs on each post, washer, **clamp nut**. Tug every wire.
11. **Capacitor, 1000 µF,** across the PCA9685's V+ and GND terminal. The stripe is the minus leg.

### Check the 5 V side

12. USB unplugged. Battery in, switch ON. 5.0 V at the PCA9685's V+ terminal and at the hub's 5 V terminal; the ESP32
    power LED lights. Switch OFF, battery out.

- [ ] Buck set to 5.0–5.1 V with nothing on its output
- [ ] Power block: feeds soldered and locked, outputs clamped, + and − right
- [ ] Capacitor at the PCA9685, stripe to GND
- [ ] 5 V measured at both ends; ESP32 lights up from the battery

## Stage 7: ribbons, remote link, servos

All ribbons lie in the floor grooves. Battery unplugged.

1. **Ribbon A (4 wires), groove G5:** hub port A → PCA9685 control header (GND, 3V3 → VCC, SDA, SCL). Leave V+ and OE empty.
2. **Ribbon C (5 wires), groove G5:** PCA9685 **CH4–CH7 PWM pins** + one GND → hub port C1–C5 (right, left, front, back, GND).
   Only the PWM row: a wire on the V+ row puts 5 V into the opto line.
3. **Ribbon D (6 wires), grooves G4 → G7:** hub port D → the dock. Push its 6-way housing down into the dock slot; its
   wires drop into G7 underneath. Note the colour of pin 1 (GND).
4. **Remote plug:** the remote's male 6-pin plug into the dock, pin 1 to pin 1 (GND, 3V3, right, left, front, back).
5. **Servos:** lift on **CH2**, grip on **CH3**, brown wire on the GND row. Their leads go out through the notch in the
   front rim, in groove G6.
6. Press every wire down into its groove. Nothing should cross the PCA9685's servo pins or the ESP32's USB socket.

- [ ] Ribbon A, ribbon C (CH4–CH7), ribbon D into the dock, pin 1 matched
- [ ] Remote plugged into the dock
- [ ] Servos on CH2 (lift) and CH3 (grip), out through the front notch

## Stage 8: first power-up tests

On the bench, not the car. Same six tests as v3, in order; stop at the first failure.

| # | Test | Pass |
| --- | --- | --- |
| 1 | Power: battery in, switch ON | ESP32 LED on, 5.0 V at the hub and the PCA9685 |
| 2 | I2C scan (USB in with the box **off**, or over Wi-Fi) | 0x40 (PCA9685) and 0x68 (MPU-6050) |
| 3 | Servos: CH2 and CH3 from the web app, gently | Lift and grip move smoothly |
| 4 | Remote: car on, right / left / front / back (CH4–CH7) | The car reacts to each, the right way |
| 5 | MPU: level, then tilt | Steady readings that change with tilt |
| 6 | Load: both servos hard at once | ESP32 does not reset |

- [ ] Tests 1–6 pass

## Stage 9: onto the car

1. **Strain relief:** a dab of hot glue where each ribbon housing meets its header (ports A, C, D, the dock, the
   PCA9685 control header) and on the remote's cable at its pads. Hot glue peels off later.
2. **A only:** stand the rails on the flat strips beside the battery lid, the battery-lead notch on the left. Thread the
   2 wide zip ties through the rail tunnels, round the chassis, and pull tight.
3. **B only:** put the v3 base (with the tray on it) back on the deck strips and tie it with 2 new wide zip ties through
   its slots, as before. The tray's grooves underneath sit over the ties, so it stays flat.
4. Battery lead into the pack. Car switch ON, box switch ON. Drive hard while moving the arm; press every remote button.
5. **Cover (A only, optional):** drop it onto the 4 rim pins; the switch lever comes up through its hole.

- [ ] Plugs glued
- [ ] Tied to the chassis, doesn't rock
- [ ] Full test on the car passes

## Wiring reference

### Power

| From | To | Wire | Groove |
| --- | --- | --- | --- |
| Battery lead + (in through the left rim notch) | Fuse holder, T5A | 18 AWG red | G1 |
| Fuse holder, other end | Switch, middle tag | 18 AWG red | G1 |
| Switch, outer tag | Buck IN+ | 18 AWG red | over the floor (short) |
| Battery lead − | Buck IN− | 18 AWG black | G1 |
| Buck OUT+ / OUT− (set to 5.0 V first) | Power block + / − post, soldered lug under the head | 18 AWG red / black | G2 → G3 → G4 |
| Power block + / − | PCA9685 V+ / GND terminal | 18–20 AWG red / black | G4 → G3 |
| Power block + / − | Hub 5 V terminal + / − | 22 AWG red / black | G4 |
| 1000 µF capacitor | Across PCA9685 V+ and GND, stripe to GND | its own legs | — |

### Signals

| Ribbon | From | To | Groove |
| --- | --- | --- | --- |
| A, 4 wires | Hub port A: GND, 3V3, SDA (GPIO21), SCL (GPIO22) | PCA9685 control header: GND, VCC, SDA, SCL | G5 |
| C, 5 wires | PCA9685 PWM pins CH4–CH7 + one GND | Hub port C1–C4 (right, left, front, back) + C5 | G5 |
| D, 6 wires | Hub port D: GND, 3V3, K1–K4 | Dock, then the remote's plug: GND, + supply, right, left, front, back | G4 → G7 |
| Servos | Lift, grip | PCA9685 CH2, CH3 (brown to GND) | G6, out the front notch |
| MPU-6050 | On the hub board | ESP32 3V3, GND, GPIO22, GPIO21 | — |

Inside one opto channel, the addresses and the channel map are unchanged from v3: see the end of `ASSEMBLY-GUIDE.md`.
