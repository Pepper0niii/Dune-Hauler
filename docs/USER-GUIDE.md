# User guide

Everything the web app can do, tab by tab. Open it at **http://192.168.4.1/** after joining the board's Wi-Fi
(see [Getting started](GETTING-STARTED.md)). It works on a phone, tablet or computer.

Contents: [The basics](#the-basics) - [Channels](#channels-tab) - [Sync](#sync-tab) - [Scenes](#scenes-tab) -
[Profiles](#profiles-tab) - [Driver](#driver-tab) - [Safe first steps](#safe-first-steps) - [Glossary](#glossary)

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
| **Min / Max / Home** | The channel can never be driven outside min/max. Home is where it goes on *Home*, scenes and boot. The **=now** buttons copy the current position into the box, so you can move the servo to a safe end and capture it |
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

- **Save / Load / Delete** profiles by name. Loading one replaces the current channel setup with the saved one
- **★ Boot profile**: mark one to load automatically at power-up. Channels still come up **off** whatever the boot
  option is (see Driver > Boot)
- **Add-ons**: installed add-on pages (such as [Project Clamp](CLAMP.md)). **Open** launches the page; **Delete**
  removes it from the board after a confirm tap
- **Servo presets**: the built-in ones plus your own
- **Backup**: *Download* saves everything (settings, profiles, scenes, sequences) as one file you can keep;
  *Restore* uploads it again. Back up before a factory reset or before re-flashing

## Driver tab

![Driver tab](img/app-driver.png)

The chip and the board itself.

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
- **Wi-Fi**: network name is fixed to the project name; set the **password**, **channel**, make it **open** (no
  password) or **hidden**. Changes apply after a reboot. Change the default password before sharing the device
- **Display**: theme, units (µs / ° / %), accent colour
- **System info**: free memory and storage, version, uptime
- **Reboot** and **Factory reset** (erases everything saved on the board: settings, profiles, scenes and sequences, then reboots. Download a backup first. Add-on *pages* are program files, not saved data, so they stay installed)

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
