# User guide

For version **4.0.0** of the 16 Channel Servo Tester. Everything the web app can do, tab by tab (the PS4 controller
has its own page: [CONTROLLER.md](CONTROLLER.md)). Open it at **http://192.168.4.1/** after joining the board's Wi-Fi
(see [Getting started](GETTING-STARTED.md)). It works on a phone, tablet or computer.

Contents: [The basics](#the-basics) - [Channels](#channels-tab) - [Calibrate a joint](#calibrate-a-joint) -
[Sync](#sync-tab) - [Scenes](#scenes-tab) - [Profiles](#profiles-tab) - [Driver](#driver-tab) -
[Project Clamp v19](#project-clamp-v19-page) - [PS4 controller](#ps4-controller) - [Safe first steps](#safe-first-steps) -
[Glossary](#glossary)

## First setup: choose your Wi-Fi password

The very first time (and after a factory reset) every page shows one screen only: **choose a new Wi-Fi password**,
10 to 63 plain characters, typed twice, not `servotester`. Until you save it nothing can be switched on (E-STOP still
works). After saving, the board restarts its Wi-Fi: join `16 Channel Servo Tester` again with the new password and open
http://192.168.4.1/ again. Forgot it? Hold the board's **BOOT** button for 5 seconds within 10 seconds of switching it
on: the password goes back to `servotester` and this screen comes back.

At most **3 phones** can be connected at the same time. If a page sends commands too fast it is told to slow down
(E-STOP and the calibration STOP are never held back).

## The basics

Every screen has the same header: a master **OUTPUT** switch and a red **E-STOP** button.

- **OUTPUT off** means the PCA9685 sends no pulses at all, whatever the channels are set to.
- **E-STOP** switches OUTPUT off and every channel off at once.
- After every power-up everything is **off**. Nothing moves until you turn a channel ON *and* OUTPUT on.
- Changes are applied live and saved on the board automatically. You can close the page; the settings stay.

Two kinds of switch, so you always know why something is not moving:

| Switch | Scope |
|---|---|
| OUTPUT (header) | the whole board |
| ON toggle (each channel card) | that one channel |

![Channels tab](img/app-channels.png)

## Channels tab

One card per channel (0-15). Each card has:

- a **name** (tap to rename, for example "Pan" or "Gripper")
- the **ON** toggle
- a live **gauge** showing where the output is right now
- a **slider**, **fine-step buttons** (small nudges) and an **exact value** box you can type into

Values can be shown in **µs** (pulse width, the servo's native unit), **degrees** or **percent**. Change this in
*Driver > Units*. Degrees need the channel's angle calibration (below) to be meaningful.

At the top: **select** checkboxes on the cards and **Enable all / Disable all**. When channels are selected a bar
appears with bulk actions (move them, centre them, copy settings, turn them on/off together).

### Channel settings

Tap the cog on a card to open **Settings**.

![Channel settings](img/app-channel-settings.png)

| Setting | What it does |
|---|---|
| **Mode** | *Servo (µs)* for servos and ESCs, *PWM %* for LEDs and motor drivers, *Raw counts* for the chip's 0-4095 steps, *Digital* for on/off loads such as relays |
| **Preset** | Fills in sensible limits for a known part (SG90, MG996R, digital servo, ESC, LED ...). Save your own with *Save as preset* |
| **Min / Max / Home** | The channel can never be driven outside min/max (trim included). Home is where it goes on *Home*, scenes and boot. **Whole numbers only.** Each box is saved on the board as soon as you leave it, and only that box changes. The **=now** buttons copy the current position into the box, so you can move the servo to a safe end and capture it |
| **Factory limits** | The outer limits min and max can never go past (shown as `min .. max`; for servos 500 .. 2500 unless a profile sets tighter ones, like Project Clamp v19). They cannot be typed over |
| **Calibrate** | Servo channels only: opens the button-only [calibration](#calibrate-a-joint) for this channel |
| **Travel time** | Seconds for a full-range move. This is a speed limit: the output glides instead of jumping. 0 means as fast as the servo can go |
| **Reverse** | Flips the direction |
| **Trim µs** | Small offset to centre a horn that is mounted a few degrees off |
| **Angle calibration** | `a0`, `a1` and `sa`: the pulse (µs) at the two reference angles, so degrees display correctly for that servo |
| **Phase delay** | Staggers when this channel's pulse starts inside the 20 ms frame. Spreading the start times of many servos reduces the peak current |
| **Sync group** | 1-8, joins this channel to a group (see Sync). **Invert in group** makes it move the opposite way, for mirrored parts |
| **Auto sweep** | Moves back and forth on its own. *Period* in seconds, *Shape* triangle / sine / saw / square, *From / To* as % of travel, *Phase* offset |
| **ESC calibration** | For brushless-motor speed controllers: the app turns the channel on, holds the **max** pulse for 4 s, then the **min** pulse for 4 s, so the ESC can learn its throttle range. Follow your ESC's own manual for when to connect its battery, and **remove the propeller first** |
| **Reset channel** | Back to factory defaults for this channel |

**Always set min and max first** when you attach a new servo or mechanism. Everything else assumes they are right.

**What the message under Min / Home / Max means.** The page only ever shows the values the board has actually stored.

- Green *Saved on the board: min ... / home ... / max ...*: done, those are the stored values.
- Red *Not saved: ...*: the board refused the change and **nothing** changed, for example *Min 1500 must be below Max
  1500*, *Home 1200 must not be above Max 1100* or *Max 9999 is above the factory limit 2500*. The boxes go back to the
  stored values. Change the other value first (for example lower Home before lowering Max), then try again.
- Red *... is not a whole number - nothing was sent*: type digits only (no decimals, no minus sign).

Nothing ever moves one value to make another one fit. (In v1.x typing Max = Min could be silently ignored, and
lowering Max could silently drag Home down with it; both are fixed.) Changing the **Mode** asks first, because it resets
Min / Home / Max to that mode's defaults.

## Calibrate a joint

Finds a joint's real min and max without you holding or pushing the mechanism. Buttons only. Open it with the
**Calibrate** button in a channel's Settings (or on the Project Clamp page). The joint must be ON, OUTPUT on and the
PCA9685 found; the page says so if not and offers a button to switch the joint on.

![Calibration](img/calibrate.png)

1. **Start**: the joint moves slowly to its **neutral** (its Home value).
2. **MAX side**: tap **+1 us** (the smallest step) or **+5 us**, or hold them to repeat, until the joint is at the end
   you want. Tap **This is the MAX**. It is saved 5 us back toward neutral, so the servo never presses on its stop.
   The joint goes back to neutral by itself.
3. **MIN side**: the same with **-1 us / -5 us**, then **This is the MIN**.
4. **Save min and max**. *Redo MAX / Redo MIN* if one looks wrong.

**Set HOME here (v3.2).** Home (neutral) only changes when you ask: nudge the joint to where it should rest and tap
**Set HOME here**. The joint does not move; the new home is saved together with min and max (and into the loaded
profile). To change only the home, tap **Save the new HOME (keep min and max)** - no need to mark the ends again.
A home outside min..max is refused; **Cancel** keeps the old home.

- The big red **STOP** bar is always at the bottom: it stops the joint where it is. **E-STOP** is next to it.
- **Cancel** at any time keeps the old limits. Pressing E-STOP, switching the joint or OUTPUT off, closing the page or
  losing Wi-Fi also cancels and keeps the old limits.
- A max below neutral (or a min above it) is refused with a message.
- The joint can never be nudged past the channel's factory limits - unless you unlock them (below).

**Changing the factory limits: Unlock.** The factory limits are the outer safety fence: Min / Max and calibration can
never go past them. To move the fence, start a calibration and tap **Unlock factory limits...**, then tap again to
confirm (it asks twice on purpose). An orange warning stays on screen while unlocked: the joint can now be nudged
anywhere in the servo's whole range (500-2500 us), so go slowly - the printed stops are inside that range.
- The end where you tap **This is the MAX / MIN** while unlocked becomes the **new factory limit** at exactly that
  spot, and Min / Max are saved 5 us inside it.
- Only a side you mark while unlocked changes its factory limit; the other side keeps its old one.
- **Cancel** (or E-STOP, joint off, closing the page) puts everything back, factory limits included.
- The next calibration is locked again and stays inside the new factory limits until you unlock again.
- If a profile is loaded, saving a calibration updates that profile too, so the board's start-up profile and
  *Load profile* keep the new limits (other edits still show the profile as *modified*).

**Joint goes the wrong way? Reverse.** Tap **Reverse direction** during calibration (any time): the joint does not move,
but from then on +1 / MAX move it the other way, so MAX is the end you want as MAX (e.g. arm UP). The numbers shown are
the real pulses (with Reverse ON the MAX end has the lower pulse). It is saved with min and max; Cancel puts it back.
Reverse mirrors around neutral, so neutral never moves.

## Sync tab

![Sync groups](img/app-sync.png)

Eight groups. A channel joins a group in its Settings. Then in this tab you can:

- **Move the group** with one slider, as a percentage of each member's own travel. Channels with different ranges all arrive together
- **Mirror**: members marked *Invert in group* move the opposite way (left and right claws of a gripper)
- **Group sweep** with a **wave stagger**: every member sweeps, each one a little later than the last, which makes a
  ripple (useful for a tentacle, a walking gait or just a demo)

## Scenes tab

![Scenes and sequences](img/app-scenes.png)

A **scene** is a saved pose: the positions of channels at one moment.

- *Save* a scene from **all channels**, only the **selected** ones, or only the **enabled** ones
- Give it a **transition time**: playing it glides there over that many seconds
- A **sequence** is an ordered list of scene steps. Each step has its own *transition* and *hold* time. Turn on
  **loop** to repeat. **Play / Stop** run it
- Playing a scene or sequence only moves channels that are ON and only while OUTPUT is on

Typical use: build "arm up" and "arm down" scenes, then a "Wave" sequence that alternates them.

## Profiles tab

![Profiles](img/app-profiles.png)

A **profile** is a complete snapshot of the setup: every channel's name, mode, limits, calibration and sync group,
plus the driver settings.

- **Save / Load / Delete** profiles by name. Loading one replaces the current channel setup with the saved one and
  switches **all outputs off** (switch channels on again when you are ready). The loaded profile is shown in the
  **status bar** at the top of every tab, with how many channels are used, calibrated or edited since loading
- **Unload** (status bar or the loaded profile's card): *Restore my previous setup* (what you had before the first
  load), *Factory defaults*, or *Keep as is* (just detach). Use **Save** to update the profile with your edits,
  **Revert** to throw the edits away, **Save as** to make a new profile. **Hide** collapses the bar
- **★ Boot profile**: mark one to load automatically at power-up. Channels still come up **off** whatever the boot
  option is (see Driver > Boot)
- **Add-ons**: installed add-on pages (such as [Project Clamp](CLAMP.md)). **Open** launches the page; **Delete**
  removes it from the board after a confirm tap
- **Servo presets**: the built-in ones plus your own
- **Backup**: *Download* saves everything (settings, profiles, scenes, sequences) as one file you can keep;
  *Restore* uploads it again. Back up before a factory reset or before re-flashing. Note: the PS4 controller's own settings (the button map, coupler channels, speeds) and the **recordings** are **not** in the backup file (they live in
  their own files on the board; write down your button map, or keep them by never doing a factory reset / full erase).

## Driver tab

![Driver tab](img/app-driver.png)

The chip and the board itself.

- **Diagrams** at the top: how the ESP32 is wired to the PCA9685 (SDA, SCL, VCC, GND, OE) and a picture of the
  driver board with all 16 channels numbered. Click a channel to jump to it
- **Status LED**: the blue **D2** LED on the ESP32 shows the health of the whole chain. **Solid** = all good (Wi-Fi
  joined, page connected, driver found). Solid with a brief dip = all good and an output is ON. **Slow blink** =
  nobody has joined the hotspot. **Double blink** = joined Wi-Fi but the page is not open. **Triple fast blink** =
  page open but the PCA9685 is not found. **Fast flicker** = starting up. You can turn it off or change its GPIO
  under *Status LED*. (The red PWR LED just shows power and cannot be controlled.)
- **Status** and **I2C scan**: shows whether a PCA9685 answers and at what address. Start here when nothing moves
- **PWM frequency**: 50 Hz suits analogue servos (preset chips for 50 Hz, 333 Hz digital servos, 1 kHz LEDs ...). The
  chip supports 24-1526 Hz. **Do not use a high frequency with an analogue servo**: it can overheat and break it
- **Oscillator**: the chip's internal clock is only roughly 25 MHz, so pulses can be a few percent off. *Correction*
  or *Calibrate* trims it if you measure the real frequency
- **Output stage**: push-pull or open-drain, inverted or not, and the **OE pin** behaviour (hardware output enable)
- **Sleep** and **SWRST** put the chip to sleep or reset it
- **I2C**: address, pins and bus speed (defaults: 0x40, GPIO21/22)
- **Boot**: what happens at power-up: everything *off* (default), *restore* the last state, or load the boot *profile*
- **Failsafe**: if no phone or browser has been connected for this many seconds while any channel is on, it acts like E-STOP (everything off). 0 disables it
- **Wi-Fi**: network name is fixed to the project name; set the **password** (10+ characters, not the default),
  **channel**, or make it **hidden**. Changes apply after a reboot. The hotspot is always WPA2 protected (there is no
  open, no-password option) and the board never joins another Wi-Fi network
- **Movement** (v3.3): *Reversed joints: same speed all the way* (on by default). Reverse mirrors a joint around its
  home; when home is not in the middle, the short side used to move slower. On = the same real speed on both sides
  (controller, Clamp page buttons, timed moves). Off = the old behaviour
- **Display**: theme, units (µs / ° / %), accent colour
- **System info**: free memory and storage, version, uptime
- **Reboot** and **Factory reset** (erases everything saved on the board: settings, profiles, scenes and sequences, the controller settings and **all recordings**, then reboots. Download a backup first. Add-on *pages* are program files, not saved data, so they stay installed)

## Project Clamp v19 page

The add-on at **/a/clamp** (Open it from the Channels banner or Profiles > Add-ons) controls the Project Clamp v19 arm,
Design B with the crab claws: a live drawing of the commanded position, big press-and-hold **Lift UP / DOWN** and
**Grip OPEN / CLOSE** buttons, **HOME**, a per-joint ON switch, E-STOP, a button to load the built-in
**Project Clamp v19** profile and **Calibrate** buttons. The current calibration (lift 1250 / 1777 / 1951 us, grip
1241 / 1773 / 1835 us, both reversed) and how to redo it: [CLAMP.md](CLAMP.md).

## PS4 controller

The gamepad icon in the header opens the controller page (`/pad`): pairing, the 5 speeds and their times, HOME speed,
*joints ON at power-up*, dead zone and which joint each stick drives. Buttons, light colours and rumble:
[CONTROLLER.md](CONTROLLER.md). Since 4.0 the same page also sets what each pad button does, the four coupler
channels, and lists the recordings (play, rename, delete).

## Safe first steps

1. Servo supply off, nothing attached, check the Driver tab sees the chip.
2. Attach one **unloaded** servo, set min/max to something conservative (for example 1000-2000 µs).
3. Switch the channel ON, OUTPUT on, move the slider slowly.
4. Raise travel limits only while watching the mechanism. If anything stalls, buzzes or heats, back off at once.
5. Use **travel time** to stop a sudden jump when you load a scene.
6. Keep one hand ready on the **E-STOP** or on the servo supply switch.

## Glossary

| Term | Meaning |
|---|---|
| PWM | The signal type: a pulse repeated 50 times a second. Servos read its width |
| µs / pulse width | How wide the pulse is. About 1000 µs = one end, 1500 = centre, 2000 = other end, for most hobby servos |
| Channel | One of the 16 outputs on the PCA9685 |
| ESC | Electronic speed controller for a brushless motor; it also takes a servo-style signal |
| I2C | The two-wire connection (SDA, SCL) between the ESP32 and the PCA9685 |
| Profile | A saved complete setup |
| Add-on | A separate web page stored on the board that you can delete without affecting the rest |

## Safety and self-repair

- **E-STOP**: the red button in the page, or the board's **BOOT** button, turns every output off at once.
- **Idle auto-off** (Driver > Boot & safety): all outputs turn off after N minutes without any activity.
- **Event log** (Driver tab): the last things the board did, live (starts, E-STOPs, phones, driver found / lost,
  profile actions, crashes).
- **Safe mode**: if the board crashes three times in a row while starting, it comes up with all outputs OFF and
  without the boot profile. The LED does a long-short flash and the page shows a red banner with the last error.
  Fix the cause (usually a bad import or a damaged setting) and reboot.
- Saved data is protected by a backup copy of each file; if a file is damaged the board restores the backup itself.
