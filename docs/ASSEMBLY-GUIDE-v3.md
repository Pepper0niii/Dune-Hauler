# Dune Hauler electronics box: assembly guide

Reference for the hub soldering, wiring and test stages used by the v4 guide. (Written for the earlier v3 box; its printed parts are not part of this repository.)

Follow the stages in order. Each one leaves something you can check before the next. The rule behind the order: inserts before anything else, electronics tested on the bench before they go in the box, the power checked before any module is connected, and the lid last. Allow one long afternoon, or two sittings if the hub still needs soldering.

## Before you start

Lay everything out on the bench and tick it off. If anything is missing, stop here: a half-built box is harder to finish than an empty one.

### Printed parts (print files v3)

| Part | Qty | What it does |
| --- | --- | --- |
| Box | 1 | Walls, floor, hub ledges, PCA9685 posts, shelf supports, corner tabs, DUNE HAULER / CCQ |
| Lid | 1 | Top with the 6 mm skirt, servo window and honeycomb |
| Shelf | 1 | Upper level: buck bay, remote pocket, dock tongue, zip-tie slots |
| Base | 1 | Saddle that sits on the car deck |
| Remote carrier | 1 | Holds the car remote PCB; presses into the shelf |
| Buck plate | 1 | Adapter plate for the LM2596 |
| Hub clamp, left and right | 2 | Hold the hub perfboard down on its ledges |
| Fit coupon | 1 | Test piece: check it before you melt any insert |

### Hardware

Every screw is 4 mm long.

| Item | Qty | Goes into |
| --- | --- | --- |
| M3 heat-set insert, 5 mm long | 10 | Box corner tabs (4 top, 4 bottom), hub clamp posts (2) |
| M2.5 heat-set insert, 4 mm long | 8 | PCA9685 posts (4), shelf supports (4) |
| M3 × 4 pan head | 10 | Base to box 4, lid to box 4, hub clamps 2 |
| M2.5 × 4 pan head | 10 | PCA9685 4, shelf 4, buck to buck plate 2 |
| M2 × 4–6 self-tapping | 2 | Remote PCB onto its carrier |
| Small zip ties, 3.6 mm wide or less | 8 | Buck plate, splitters, fuse holder, wire anchors |
| Zip ties 4.8 mm wide or more | 2 | Base round the car chassis |

### Electronics

| Item | Qty | Note |
| --- | --- | --- |
| Hub perfboard, 9 × 7 cm | 1 | With the ESP32 headers, MPU-6050 header, opto sockets and ports A–D (Stage 3) |
| ESP32 DevKit | 1 | Plugs into the hub |
| MPU-6050 (GY-521) | 1 | Plugs into the hub |
| PC817 optocouplers + resistors | 4 + 4 | Your tested resistor value, 330 Ω–1 kΩ |
| PCA9685 servo driver | 1 | |
| LM2596 buck module | 1 | Or the Pololu D24V50F5 later |
| Car remote PCB (XX326T) | 1 | With its six wires and plug |
| Mini toggle switch, 6 mm (Voltaat) | 1 | Rated 6 A |
| 5 × 20 mm fuse holder + T5A slow-blow fuse | 1 | |
| 3-way lever splitters | 2 | One for +5 V, one for GND |
| 1000 µF capacitor, 16 V or more | 1 | |
| 2-pin screw terminal, 5 mm | 1 | Hub 5 V input |
| Rainbow Dupont ribbon, female–female | 3 strips | 4-wire (port A), 5-wire (port C), 6-wire (port D) |
| Silicone wire, red and black | about 50 cm each | 18 AWG for power in, 22 AWG to the hub |
| Battery lead with your car connector | 1 | Comes up from the Duratrax pack |

### Tools

- Soldering iron with a heat-set insert tip (or a plain conical tip you don't mind), set to about 230–245 °C
- Solder, flux, heat-shrink, a heat gun or lighter
- Multimeter (continuity and DC volts)
- Small Phillips screwdrivers, flush cutters, wire strippers, tweezers, needle-nose pliers
- A small flat screwdriver for the buck's trim pot
- Hot glue gun (for strain relief at the end)
- USB cable for the ESP32

### Safety

- Keep the battery unplugged until Stage 6 says to plug it in. A NiMH pack can deliver tens of amps into a short.
- Never connect the buck's output to anything until you have set and measured 5.0 V.
- Switch the box off before plugging in the USB cable to flash the ESP32.

## Stage 1: check the prints and the fit coupon

The coupon tells you whether the holes in the real parts will work. Ten minutes here saves a ruined box.

1. Peel every part off the plate once it has cooled. PETG releases from textured PEI when cold; forcing it warm can bend thin walls.
2. Clean off strings and blobs. Run a hobby knife round the inside of the switch hole, the USB window and the battery-lead slot.
3. Test the coupon:
   - **M3 insert holes 4.8 / 4.9 / 5.0 mm.** Melt one insert into each. The box uses 4.9: the insert should sink straight under light pressure and sit flush, with no plastic bulging around it.
   - **M2.5 insert holes 3.7 / 3.9 / 4.1 mm.** Same test. The PCA9685 posts and shelf supports use 3.9.
   - **Screw pilots.** M2 into 1.7 mm and M2.5 into 2.1 mm should bite firmly. M3 should pass freely through 3.4 mm.
   - **Switch hole, 6.4 mm.** Your Voltaat toggle's bushing should pass through, and both nuts should thread on.
   - **Dock slots 2.65 / 2.80 / 2.95 mm.** Find the one that holds a 6-way Dupont housing snugly. The shelf uses 2.75.
   - **Press tab.** The small tab should press into the pocket beside it and stay put. The remote carrier uses the same fit.
4. If a fit is wrong, sort it out before you go on. Holes that are too tight can usually be fixed with a drill bit turned by hand; holes that are too loose need a reprint.
5. Dry-fit, with no screws or inserts yet:
   - Shelf sits on its two rear corbels and two front columns.
   - Lid's skirt drops over the box walls.
   - Box sits on the base.
   - Remote carrier presses into the shelf pocket.

- [ ] Coupon passes, or the fit that is off has been dealt with
- [ ] All parts dry-fit without forcing

## Stage 2: heat-set inserts

All 18 inserts go in now, while the parts are empty and you can reach every hole. The iron touches nothing but brass, so there's no risk to the electronics later.

**Technique:** iron at about 230–245 °C. Set the insert on the hole, knurled end down, and let the tip push it in under its own weight plus a light press. Go slowly and keep it straight. Stop when the top is flush. While the plastic is still soft, press it flat with the side of a cold steel tool (a spanner works) so it sets flush and square. Let it cool for 20 seconds before the next one.

| Where | Insert | Qty | From which side |
| --- | --- | --- | --- |
| Box corner tabs, top face | M3 × 5 | 4 | From above. The lid screws into these. |
| Box corner tabs, bottom face | M3 × 5 | 4 | Turn the box upside down. The base screws into these. |
| Hub clamp posts (inside the box, one front edge, one rear edge of the hub area) | M3 × 5 | 2 | From above. The clamp dogs screw into these. |
| PCA9685 posts (floor, front right) | M2.5 × 4 | 4 | From above |
| Shelf supports: two corbels on the rear/left wall, two round columns in front of the hub | M2.5 × 4 | 4 | From above |

Tips:

- Do the bottom tab inserts with the box upside down on a flat board, so the walls don't sag.
- If an insert goes in crooked, reheat it and pull it out with pliers while it's hot. Let the hole cool, then try again.
- After all 18, test each one: an M3 or M2.5 screw should thread in by hand and the insert must not spin.

- [ ] 8 tab inserts (4 top, 4 bottom)
- [ ] 2 hub clamp inserts
- [ ] 4 PCA9685 inserts
- [ ] 4 shelf support inserts
- [ ] Every insert takes a screw without spinning

## Stage 3: solder the hub and test it on the bench

The hub is the one board everything plugs into. Build and test it outside the box: if something is wrong, you fix it with the board in your hand, not at the bottom of a box. If your hub is already soldered, skip to step 5.

### Hub layout (9 × 7 cm perfboard)

- **ESP32:** two 15-pin female header rows in the middle, USB-C pointing to the **rear edge** so it lines up with the USB window in the rear wall.
- **MPU-6050:** a female header for its pins, so the module sits flat. Put a small standoff or a dab of hot glue under its far edge so it can't rattle.
- **Optos:** four PC817s in a DIP socket (or female header), each with its resistor also in a socket.
- **Ports along the front edge**, each a female header strip:
  - Port A (4 pins), port B (4), port C (5), port D (6), plus a spare GPIO strip.
  - Write each name next to its strip with a fine marker.
- **5 V screw terminal** on the edge nearest the left-wall channel, plus two rails along the board edge: 5 V and GND.
- Leave the four corners empty. The board rests on the box's corner ledges, and the clamp dogs press its front and rear edges.

### What connects to what on the hub

| Hub part | Connects to |
| --- | --- |
| 5 V terminal + | 5 V rail → ESP32 VIN |
| 5 V terminal − | GND rail → ESP32 GND |
| Port A: GND, 3V3, SDA, SCL | GND rail, ESP32 3V3, GPIO21, GPIO22 |
| Port B (spare I2C): GND, 3V3, SDA, SCL | Same four as port A |
| MPU header: VCC, GND, SCL, SDA, AD0, INT | ESP32 3V3, GND, GPIO22, GPIO21, GND (address 0x68), GPIO19 (optional) |
| Port C pins 1–4 (from PCA9685 CH4–CH7) | Each through its resistor to the anode (pin 1) of opto 1–4 |
| Port C pin 5 (GND) | All four opto cathodes (pin 2) |
| Opto emitters (pin 3), all four | GND rail (shared with the remote) |
| Port D pin 1 GND, pin 2 3V3 | GND rail, ESP32 3V3 |
| Port D pins 3–6 (K1–K4) | Collector (pin 4) of opto 1–4: right, left, front, back |
| Spare GPIO strip | GPIO 32, 33, 25, 26, 27, 14, 3V3, GND |

### Steps

1. Solder the lowest parts first: sockets and female headers. Tape each in place so it stays square while you solder the first pin.
2. Solder the rails, using bare tinned wire along the board edge.
3. Solder the short links from the table above. Keep the opto resistors in the anode line. **Never replace a resistor with a wire**: the PCA9685 pin and the opto LED would both fail.
4. Solder the 5 V screw terminal.
5. **Cold check, multimeter on continuity, nothing plugged in:**
   - Every port pin beeps to the right ESP32 header pin.
   - No beep between 5 V and GND, between 3V3 and GND, or between 5 V and 3V3.
6. Plug in the ESP32, the MPU-6050, the optos and the resistors.
7. **Bench test with USB only:**
   - Flash the firmware.
   - Run an I2C scan. The MPU should answer at 0x68.
   - The PCA9685 test comes after the power stage, when it has a real 5 V supply.

- [ ] Hub soldered, ports labelled
- [ ] Continuity checked, no shorts between 5 V, 3V3 and GND
- [ ] ESP32 flashes, MPU found at 0x68

## Stage 4: build the shelf on the bench

Everything that lives on the shelf is mounted now, with the shelf flat on the table. The shelf does not go into the box until Stage 7.

1. **Leads on the buck first** (solder them now, while it's loose):
   - IN+ red 18 AWG and IN− black 18 AWG, about 15 cm each.
   - OUT+ red and OUT− black, 18 AWG, about 8 cm each.
   - Heat-shrink every joint, and mark IN and OUT on the wires with a marker. Swapping them destroys the buck.
2. **Buck onto the buck plate:** two M2.5 × 4 screws, which tap into the plate's posts. Turn them until snug, not tight.
3. **Plate onto the shelf:** set it in the buck bay and zip-tie it through the four slots. Keep the trim pot where a screwdriver can reach it from above.
4. **Lever splitters:** zip-tie both splitters in the space between the buck bay and the front edge of the shelf, levers facing up. Mark one + and one −.
5. **Dock:**
   - Take the 6-wire ribbon (port D).
   - Push one end's 6-way housing into the dock slot on the shelf tongue from the rear, wires going down through the opening.
   - It should hold snugly, just as it did in the coupon.
   - Leave the other end loose; it plugs into hub port D in Stage 7.
   - Note which colour is pin 1 (GND).
6. **Remote onto its carrier** (it goes into the box later):
   - Two M2 self-tapping screws through the PCB holes into the carrier posts. The LED and the slide switch overhang one edge; leave the slide switch on.
   - Tie the six wires through the carrier's slots so a pull on the plug never reaches the solder pads.
   - The remote's plug must be **male** pins (a 6-pin male header) to mate with the female housing in the dock. Wire it in the same pin order as port D: GND, 3V3, right, left, front, back.

- [ ] Buck leads soldered, IN and OUT marked
- [ ] Buck on its plate, plate tied into the bay
- [ ] Two splitters tied down, + and − marked
- [ ] Port D ribbon seated in the dock
- [ ] Remote screwed to its carrier, wires tied, male plug in the right order

## Stage 5: fit the floor parts in the box

Work from the walls inward: the parts against the left wall go in first, then the hub, then the PCA9685. The battery stays unplugged and the fuse stays out of its holder.

1. **Base onto the box:** four M3 × 4 up through the base into the bottom tab inserts. Do this now, while the box is empty and easy to turn over.
2. **Switch:**
   - Solder two 18 AWG red wires to it first, about 10 cm each: one on the **middle** tag (from the fuse), one on **one outer** tag (to the buck). Heat-shrink both.
   - From inside, push the bushing out through the 6.4 mm hole in the left wall (the hole beside CCQ, above the battery slot).
   - Inner nut on the inside, outer nut and washer outside. Tighten by hand plus a quarter turn; PETG cracks if you crank it.
   - Point the lever so that **up is ON**, and remember it.
3. **Battery lead:**
   - Feed the bare end in from outside through the slot low on the left wall. Your car connector stays outside the box.
   - Leave about 15 cm inside.
   - Zip-tie the lead to the anchor just inside the slot, so a tug on the plug stops there and never reaches the fuse.
4. **Fuse holder:**
   - Lay it on the channel floor (the strip between the hub area and the left wall), just after the entry.
   - Zip-tie it to the anchors.
   - Solder the battery lead's **red (+)** to one end of the holder, and the switch's **middle-tag** wire to the other end.
   - Leave the battery **black (−)** loose for now; it goes to the buck in Stage 6.
   - **Leave the fuse cartridge out.**
5. **Hub:**
   - Lay it on the four corner ledges, ESP32's USB-C facing the rear wall window.
   - Fit the two clamp dogs over its front and rear edges, one M3 × 4 each, into the clamp post inserts.
   - Tighten until the board can't move. The board's own corner holes aren't used.
   - Check that a USB-C cable reaches the ESP32 through the rear window.
6. **PCA9685:**
   - Four M2.5 × 4 into its posts at the front, servo pin rows facing up.
   - Put the V+ screw terminal on the side facing the hub, so the power wires stay short.
   - Look down from above: the servo pins should sit under where the lid's servo window will be.

- [ ] Base screwed on
- [ ] Switch in the left wall, wired, up = ON
- [ ] Battery lead in through the slot and tied to its anchor
- [ ] Fuse holder tied down and wired, fuse still out
- [ ] Hub clamped, USB reachable through the rear window
- [ ] PCA9685 screwed down

## Stage 6: power: set the buck to 5 V, then wire the 5 V side

The buck gets set to 5.0 V with **nothing on its output**. Only then is anything connected to it. An LM2596 can come out of the bag set to 12 V or more, which would kill the ESP32 and the PCA9685 at once.

Rest the finished shelf on the edge of the box or beside it while you wire, not screwed in. Cut the power wires long enough that the shelf can still lift out and lie beside the box: that slack loop is what lets you work on it later.

### Input side (7.2 V)

1. Solder the switch's **outer-tag** wire to the buck's **IN+** lead. Heat-shrink the joint.
2. Solder the battery lead's **black (−)** to the buck's **IN−** lead. Ground is not switched or fused; that's intended.
3. **Check before power:**
   - Switch OFF.
   - Multimeter on continuity across the battery connector's two pins. It must not beep steadily (a short chirp as the buck's capacitor charges is fine).
   - Buck OUT+ and OUT− are not touching anything.

### Set 5.0 V

4. Push the T5A fuse into its holder. Plug in the battery. Switch ON.
5. Measure the buck's input: 7.2–8.4 V depending on charge.
6. Measure across OUT+ and OUT−, and turn the trim pot until it reads **5.0–5.1 V**:
   - The pot is multi-turn and may need 10 or more turns before the reading moves.
   - On most LM2596 boards, counter-clockwise lowers the voltage.
7. Switch OFF.

### Output side (5 V)

8. **Buck OUT+ → splitter (+)** and **OUT− → splitter (−)**. Strip about 11 mm, push the wire in fully, close the lever. Tug each wire to check it.
9. **Splitter (+) → PCA9685 V+ terminal** and **splitter (−) → PCA9685 GND terminal**, both 18–20 AWG and as short as the slack loop allows. These carry the servo current.
10. **Splitter (+) → hub 5 V terminal (+)** and **splitter (−) → hub 5 V terminal (−)**, both 22 AWG. This feeds only the ESP32 and is also the common ground for the optos and the remote.
11. **Capacitor, 1000 µF:**
    - Put it across the PCA9685's V+ and GND: either its legs go into the screw terminal beside the wires, or into the capacitor pads on the board.
    - The **stripe is the minus leg**. Backwards, an electrolytic can burst.

### Check the 5 V side

12. Unplug the USB cable if it's in. Switch ON.
13. Measure 5.0 V at the PCA9685 V+ terminal and at the hub 5 V terminal. The ESP32's power LED should light.
14. Switch OFF and unplug the battery before the next stage.

- [ ] Buck input wired through the fuse and switch
- [ ] Buck set to 5.0–5.1 V with nothing on its output
- [ ] Splitters feed the PCA9685 (thick) and the hub (thin)
- [ ] Capacitor at PCA9685 V+, stripe to GND
- [ ] 5 V measured at both ends; ESP32 lights up from the battery

## Stage 7: ribbons, shelf in, remote in

The floor ribbons go on before the shelf, because once the shelf is screwed down the floor is hard to reach. The battery stays unplugged for this whole stage.

**PCA9685 pin rows:** each channel is a column of three pins: GND (black), V+ (red) and PWM (signal). Ribbon C uses only the **PWM pins** of CH4–CH7 plus one GND pin. A wire on the V+ row puts 5 V into the opto line.

1. **Ribbon A (4 wires): hub port A → PCA9685 control header.**
   - GND → GND, 3V3 → VCC, SDA → SDA, SCL → SCL.
   - Leave the header's V+ and OE pins empty.
2. **Ribbon C (5 wires): PCA9685 → hub port C.**
   - CH4 PWM → C1 (right), CH5 PWM → C2 (left), CH6 PWM → C3 (front), CH7 PWM → C4 (back).
   - Any channel's GND pin → C5.
   - Check the channel numbers: CH4–CH7, not CH3–CH6 as in older sketches.
3. **Ribbon D:** plug the loose end of the dock ribbon into hub port D. Its pin 1 (GND) must be the same colour as pin 1 in the dock.
4. **Servos:** lift servo into CH2, grip servo into CH3, brown/black wire on the GND row. Lead both cables up towards where the lid's servo window will be.
5. **Tidy the wires:**
   - Run the ribbons and the 5 V wires along the channel by the left wall.
   - Tie them loosely to the anchors.
   - Nothing should cross over the PCA9685's servo pins or the ESP32's USB socket.
6. **Shelf in:**
   - Lower it onto the two rear corbels and the two front columns.
   - Before screwing it down, look under it from every side. No wire may be trapped between the shelf and a support, and the ribbons must not be bent hard at the plugs.
   - Then fit the four M2.5 × 4 screws into the support inserts.
7. **Remote in:**
   - Press the carrier into its pocket on the shelf until it sits flat.
   - Plug the remote's male plug into the dock, pin 1 to pin 1.
   - The LED and the remote's slide switch overhang the gap beside the pocket; make sure nothing presses on them.

- [ ] Ribbon A: hub → PCA9685 control header
- [ ] Ribbon C: CH4–CH7 PWM pins + GND → port C
- [ ] Ribbon D: hub → dock, pin 1 matched
- [ ] Servos on CH2 (lift) and CH3 (grip)
- [ ] Shelf screwed down, nothing trapped
- [ ] Remote carrier pressed in and plugged into the dock

## Stage 8: first power-up tests

Test with the lid off and the box on the bench, not on the car. Go in this order and stop at the first failure: each test depends on the one before it.

| # | Test | How | Pass | If it fails |
| --- | --- | --- | --- | --- |
| 1 | Power | Battery in, switch ON | ESP32 LED on, 5.0 V at the hub terminal and PCA9685 V+ | Fuse blown = a short: switch off, look for a bridged wire. No voltage: check the switch tags and the splitter levers. |
| 2 | I2C | Serial monitor, I2C scan (USB plugged in with the box **off**, or watch over Wi-Fi) | 0x40 (PCA9685) and 0x68 (MPU-6050) | Swap SDA/SCL on ribbon A; check 3V3 reaches the PCA9685 VCC. |
| 3 | Servos | Command CH2 and CH3 from the web app, gently first | Lift and grip move smoothly | Plug turned round on the pins; servo on the wrong channel. |
| 4 | Remote | Turn the car on. Press right, left, front, back in the app (CH4–CH7) | The car reacts to each one, the right way | Nothing at all: port D pin order or the remote's 3V3. One button wrong: two ribbon wires swapped. |
| 5 | MPU | Read the MPU values with the car level, then tilt it | Steady readings, they change when tilted | Loose header; re-seat the module. |
| 6 | Load | Move both servos at once, hard | ESP32 does not reset | Check the capacitor; the LM2596 may be at its limit (see Pololu upgrade below). |

When the USB cable is in for flashing or the serial monitor, keep the box switch **off**. Most DevKits have a diode that stops USB and VIN fighting, but switching off removes the question.

**About the buck:** the LM2596 needs about 1.5 V more input than output and gives about 2 A continuous. If test 6 resets the ESP32, or it resets later on the car when you drive hard, the fix is the Pololu D24V50F5 (5 V, 5 A, 6–38 V in): it goes in the same bay on a new buck plate, with the same four wires.

- [ ] Tests 1–6 pass on the bench

## Stage 9: close the box and mount it on the car

Only close the box once every test in Stage 8 passes.

1. **Strain relief** (the car shakes, and single Dupont plugs walk loose):
   - Once everything works, put a small dab of hot glue where each ribbon housing meets its header: ports A, C, D, the dock and the PCA9685 control header. Hot glue peels off later if you need to unplug.
   - Glue the remote's cable to its carrier.
2. **Lid:**
   - Switch OFF, battery unplugged.
   - Feed the two servo leads up through the lid's servo window.
   - Lower the lid so its skirt drops over the walls. Check no wire is pinched at the rim.
   - Four M3 × 4 through the lid corners into the top tab inserts. Snug, not tight.
3. **Servo leads:** zip-tie them to the lid beside the window, so a pull from the arm never yanks the pins on the PCA9685.
4. **On the car:**
   - Stand the base's rails on the flat strips beside the battery lid. The battery-lead notch goes on the left, over the car's cable hole.
   - Pass the two wide zip ties through the base's tie slots and round the chassis, then pull them tight.
   - The box should not rock when you push it.
5. **Connect and run:** plug the battery lead into the pack's box connector. Car switch ON, box switch ON.
6. **Final test on the car:**
   - Drive hard while moving the arm.
   - Press every remote button from the app.
   - Watch the MPU readings.
   - If the ESP32 resets while you drive, that's the buck upgrade from Stage 8.

- [ ] Plugs glued, remote cable glued
- [ ] Lid on, no wire pinched, servo leads tied
- [ ] Box tied to the chassis, doesn't rock
- [ ] Full test on the car passes

## Wiring reference

Every connection in the box, in one place to check against.

### Power

| From | To | Wire |
| --- | --- | --- |
| Battery lead + (in through the left-wall slot) | Fuse holder, T5A | 18 AWG red |
| Fuse holder, other end | Switch, middle tag | 18 AWG red |
| Switch, outer tag | Buck IN+ | 18 AWG red |
| Battery lead − | Buck IN− | 18 AWG black |
| Buck OUT+ / OUT− (set to 5.0 V first) | Splitter + / splitter − | 18 AWG red / black |
| Splitter + / − | PCA9685 V+ / GND terminal | 18–20 AWG red / black |
| Splitter + / − | Hub 5 V terminal + / − | 22 AWG red / black |
| 1000 µF capacitor | Across PCA9685 V+ and GND, stripe to GND | Its own legs |

### Signals

| Ribbon | From | To |
| --- | --- | --- |
| A, 4 wires | Hub port A: GND, 3V3, SDA (GPIO21), SCL (GPIO22) | PCA9685 control header: GND, VCC, SDA, SCL |
| C, 5 wires | PCA9685 PWM pins CH4, CH5, CH6, CH7 + one GND | Hub port C1–C4 (right, left, front, back) + C5 |
| D, 6 wires | Hub port D: GND, 3V3, K1, K2, K3, K4 | Dock on the shelf, then the remote's plug: GND, + supply, right, left, front, back button pads |
| MPU-6050 | Plugged into the hub: VCC, GND, SCL, SDA, AD0, INT | ESP32 3V3, GND, GPIO22, GPIO21, GND, GPIO19 (optional) |
| Servos | Lift servo, grip servo | PCA9685 CH2, CH3 (brown/black to GND) |

### Inside one opto channel (the same for all four)

PCA9685 CHn PWM → resistor (your tested value, 330 Ω–1 kΩ) → PC817 pin 1 (anode). Pin 2 (cathode) → port C5 GND. Pin 4 (collector) → port D button line. Pin 3 (emitter) → hub GND, which is also the remote's ground. The firmware sets the channel fully on to press the button and fully off to release it.

### Addresses and channels

| Item | Value |
| --- | --- |
| PCA9685 | I2C 0x40 |
| MPU-6050 | I2C 0x68 (AD0 to GND) |
| Lift / grip | CH2 / CH3 |
| Remote right / left / front / back | CH4 / CH5 / CH6 / CH7 |
| Spare GPIO | 32, 33, 25, 26, 27, 14. Avoid 0, 2, 12, 15 (boot pins). |
