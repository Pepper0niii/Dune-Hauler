# Changelog

Versions follow the `VERSION` constant in `16-channel-servo-tester/src/app.py`. Newest first. A timeline, the firmware
each version needs and how to update: [docs/VERSIONS.md](docs/VERSIONS.md). Features by area: [docs/FEATURES.md](docs/FEATURES.md).

| Version | Date | Headline | Firmware |
|---|---|---|---|
| [4.1.0](#410-2026-11-29---couplers-held-to-press-optocouplers) | 2026-11-29 | couplers held to press, optocouplers | - |
| [4.0.0](#400-2026-11-24---button-assignment-couplers-unlimited-recordings) | 2026-11-24 | button assignment, couplers, unlimited recordings | - |
| [3.7.0](#370-2026-11-16---blinking-red-when-something-is-wrong) | 2026-11-16 | blinking red when something is wrong | - |
| [3.6.0](#360-2026-11-16---light-bar-shows-the-speed) | 2026-11-16 | light bar shows the speed | - |
| [3.5.0](#350-2026-11-16---five-speed-levels-times-set-in-the-app) | 2026-11-16 | five speed levels, times set in the app | - |
| [3.4.0](#340-2026-11-16---d-pad-up--down-change-the-speed) | 2026-11-16 | D-pad up / down change the speed | - |
| [3.3.0](#330-2026-11-16---reversed-joints-keep-the-same-speed-all-the-way) | 2026-11-16 | reversed joints keep the same speed all the way | - |
| [3.2.0](#320-2026-11-15---controller-only-driving-rumble-at-the-limits-slow-home-set-home-in-calibration) | 2026-11-15 | controller-only driving, rumble, slow HOME, Set HOME | - |
| [3.1.0](#310-2026-11-15---wi-fi-that-stays-up-with-bluetooth-on) | 2026-11-15 | Wi-Fi that stays up with Bluetooth on | **rebuilt** |
| [3.0.0](#300-2026-11-15---ps4-controller) | 2026-11-15 | PS4 controller | **new (PAD)** |
| [2.0.1](#201-2026-11-13---calibration-really-saves-reverse-in-calibration-finer-clamp-buttons) | 2026-11-13 | calibration really saves, Reverse in calibration | - |
| [2.0.0](#200-2026-11-11---one-app-values-that-never-change-by-accident) | 2026-11-11 | one app, values that never change by accident | **new (ROMFS)** |
| [1.1.0](#110---add-ons-project-clamp-friend-ready-docs) | 2026-11-08 | add-ons, Project Clamp, friend-ready docs | - |
| [1.0.0](#100---16-channel-servo-tester) | 2026-11-08 | 16 Channel Servo Tester | stock |

## 4.1.0 (2026-11-29) - couplers held to press, optocouplers

App-only update (no firmware change, `/data` untouched). For driving the car through optocouplers on the remote's PCB.

- **Hold to press:** a coupler is pressed (its channel's max end) only while its button is held, and released (min end)
  when you let go. In 4.0 a tap toggled it, so one tap of "front" drove the car until the next tap.
- **Never opposite buttons:** right + left, or front + back, held together = both released. Right + front (turn while
  driving) still works.
- **Digital mode works:** a coupler channel can be set to *Digital* ("Relay / on-off switch" preset): held = output
  fully on, released = fully off. In 4.0 a Digital coupler only buzzed (`pad_ok` keeps Digital channels away from the
  sticks; couplers now use their own `cp_ok`).
- **Safe states:** E-STOP, a lost controller and *joints ON* (SHARE 1 s) put every coupler back to released; a held
  button only presses if the press started while the coupler could move (a button already down at reconnect, after an
  E-STOP or when its channel comes on does nothing until pressed again); a calibration releases a held coupler. A
  coupler is written only when its pressed / released state changes, so the phone can still move that channel.
- Tests: `test_coupler.py` rewritten for hold / interlock / Digital / safety (56 checks pass); `test_assign.py` updated
  for hold (two checks). All 13 suites pass on CPython. **Not run on a board.**

## 4.0.0 (2026-11-24) - button assignment, couplers, unlimited recordings

App-only update (no firmware change, `/data` untouched). Two new modules, `padmap.py` and `rec.py`; `pad.py` calls them.

- **Button assignment** (controller page, card *Buttons*): any function on any of the 15 buttons. Functions: everything
  the pad did (E-STOP, joints, HOME, speed / position, slower, faster, grip -/+), the four couplers, Record and Play for
  each recording. Today's map is the default. One function per button: a taken button frees the old function and the
  page says so; E-STOP can never be left without a button; *Reset to defaults*. Saved in `pad.json` (only when it
  differs from the default, so an untouched board's file is unchanged), effective at once.
- **Four couplers** (right, left, front, back): default channels CH4 / CH5 / CH6 / CH7 (first free after the clamp's
  CH2, CH3), editable on the page. The button moves a coupler to its other end (the channel's min / max from its
  calibration); only that channel moves. Defaults: Circle right, Square left, Triangle front, L3 back.
- **Recording** (default Record = R3): the first press saves the arm pose, every change of the arm joints is kept with
  its timing, the next press saves *Rec N*. One small file per recording (`rec<N>.json`, differences packed, about 250
  bytes for 14 poses of lift + grip over 8 s); unlimited count, limited by flash: low flash refuses a new recording
  (rumble + message) and never touches the old ones. At most 400 points / 5 minutes per recording (ends with rumble).
  The page lists them: Play / Stop, Rename, Delete, flash left. **Play** eases to the first pose, replays at the
  original timing through the normal limit clipping and stops on any Play button, E-STOP, controller lost, a joint
  switched off or calibration. Couplers are not recorded. Phone status shows REC / PLAY and the name.
- Big lists (buttons, recordings) are built when each phone's turn comes (`Client.later`, new `App.bcl`): a phone's
  queue holds only 8192 bytes.
- Size: the two new modules compile to 3,008 + 6,228 bytes; all app code in ROMFS is 73,825 bytes of the 128 KB partition.
  Not measured on a board yet: free RAM at cold boot, flash left on the real file system.
- Not in the backup download and deleted by *Factory reset*: the controller settings (button map, coupler channels) and the
  recordings (known gap, see DEVELOPER).
- Tests: `test_assign.py`, `test_coupler.py`, `test_rec.py` (126 new `check(...)` calls, 541 in 13 suites; 565 PASS lines as some run in loops); `board_check.py` also
  makes and deletes one typical recording and prints RAM / flash in bytes; `dev/shot_pad.py` clicks through the page.

## 3.7.0 (2026-11-16) - blinking red when something is wrong

- Light bar **blinks red / off** (~1.7 per second) while the servo driver board (PCA9685) is not found or the board is
  in safe mode; it wins over every other colour. Solid red is still "very fast". 3 lines in `pad_color`, no new loop.
- Docs (same version, no code change): new front page with an audience guide, [OVERVIEW](docs/OVERVIEW.md) for
  colleagues, [FEATURES](docs/FEATURES.md), [VERSIONS](docs/VERSIONS.md), [ARCHITECTURE](docs/ARCHITECTURE.md)
  (Mermaid diagrams), [STATS](docs/STATS.md) with charts from the new `tools/stats.py`, `tools/README.md`; controller,
  Clamp, user, troubleshooting, getting-started and developer guides updated to 3.7; screenshots regenerated.

## 3.6.0 (2026-11-16) - light bar shows the speed

- Controller light bar = speed level: blue very slow, cyan slow, green normal, yellow fast, **red very fast**.
  Red was E-STOP before, so E-STOP is now white and "joints off" dim white (was orange); calibrating stays purple.
  Speed / position mode no longer has its own colour (OPTIONS still buzzes). Two changed lines + the colour table.

## 3.5.0 (2026-11-16) - five speed levels, times set in the app

- **5 speed levels** (was 3): very slow / slow / normal / fast / very fast, default 8 / 4 / 2 / 1 / 0.5 s for a full
  sweep with the stick all the way. D-pad up / down and R1 / L1 step through them. A board's old setting moves to the
  same speed on the new scale (slow -> slow, normal -> normal, fast -> fast), once.
- **The five times are editable** on the controller page (0.1-60 s each). Stored small on purpose (team: simple
  features must not take space): five whole numbers in tenths of a second inside the existing `pad.json` - about 20
  bytes, no new file, no new module; the old built-in table was removed so the defaults exist once.
- Tests: 12 new checks (levels, each time, migration once, strict validation, saved across restart, file size, an
  edited time really drives the stick).

## 3.4.0 (2026-11-16) - D-pad up / down change the speed

Team request: the up and down buttons should change the speed of the controls.
- **D-pad up = faster, D-pad down = slower** (slow / normal / fast, the same levels as R1 / L1, which still work).
  One press = one level with a short buzz; already at the fastest / slowest = a longer buzz. No auto-repeat.
- The lift no longer steps with D-pad up / down (left stick still drives it); D-pad left / right still step the grip.
- Board profile backed up before the update and untouched by it. Tests: 7 new checks in `dev/test_pad.py`.

## 3.3.0 (2026-11-16) - reversed joints keep the same speed all the way

Team request: "when the servo is near the min or the max it gets slower - turn this off and put the option in the app".
Cause: Reverse mirrors a joint around its home and scales each side to fit, so on the side between home and the
closer end one value-us was less than one real us. With the team's new profile (Lift home 1777 in 1250..1951, Grip
home 1773 in 1241..1835) the joint moved 3x (Lift) and 8.6x (Grip) slower there.
- New setting **Settings > Movement > Reversed joints: same speed all the way** (`rveven`, default ON): steps and
  speeds are real us on both sides of home - controller sticks, D-pad, HOME glide, position-mode glide, the Clamp
  page's hold buttons, and timed moves (scene transitions use the real distance so every joint still arrives on time).
  Limits, home and positions are unchanged; OFF gives the 3.2 behaviour.
- The board's new profile was backed up before the update and is not changed by it; the Clamp add-on's built-in
  profile now has the same numbers (Lift 1245 / 1250 / 1777 / 1951 / 1956, Grip 735 / 1241 / 1773 / 1835 / 2256).
- Tests: 12 new checks in `dev/test_pad.py` with those numbers (real speed both sides, setting off = old behaviour,
  D-pad, end stop + rumble, HOME, scene timing).

## 3.2.0 (2026-11-15) - controller-only driving, rumble at the limits, slow HOME, Set HOME in calibration

Team requests after using 3.1 with the real arm and a DualShock 4 (the board's calibration was backed up first and is
not touched by the update; the Clamp add-on's built-in profile now carries the new numbers: Lift 1245 / 1250 / 1500 /
1951 / 1956, Grip 735 / 1600 / 2000 / 2245 / 2256, both reversed).

- **Rumble at a limit keeps going** while the stick (or D-pad) pushes into min or max - also when the joint was
  already there - and stops within 0.25 s of letting go (was: one short pulse, only on the way in). Position mode too.
- **Ready to drive without a phone:** the first controller connection after power-up switches the mapped joints ON
  (and OUTPUT). Profiles do not store "on", so a boot profile always came up with the joints off. Setting on the
  controller page (*Joints ON when the controller connects after power-up*, default on). After an E-STOP or a lost
  controller it is still SHARE 1 s.
- **Cross (HOME) glides** to neutral instead of jumping: *HOME speed* on the controller page, 1-20 s for a full
  min-max travel (default 3). Moving a stick takes that joint back; E-STOP cancels.
- **Calibration: Set HOME here.** Move the joint to where it should rest and tap; saved with min and max - or alone
  (*Save the new HOME*, min and max kept) - into the channel and the loaded profile, like the limits. Cancel restores.
- **Home edits no longer move the joint when Reverse is on.** Reverse mirrors around Home, so a new Home moved every
  position of the joint; the change now keeps the real output still (main page and calibration).
- Fixed: the calibration page's *Go to neutral* button never worked (it shared its id with a marker on the bar).
- Fixed: the backup download (`/api/export`) stopped after ~2.7 KB; it now sends one channel / profile at a time.
- Tests: 25 new checks in `dev/test_pad.py` (with the team's calibration) and 14 in `dev/test_calib.py`.

## 3.1.0 (2026-11-15) - Wi-Fi that stays up with Bluetooth on

The team reported: the Wi-Fi does not connect, and when it does it barely works, drops and comes back. Found on the
real board with a second (USB) Wi-Fi card on the laptop and a phone-like load test (`backup`-style tools: page loads,
a WebSocket sending 10 slider moves a second, pings) - four causes:

1. **The Bluetooth search for new controllers ran all the time** (3.0 opened pairing by default). It shares the radio
   with Wi-Fi: with it on, **2 of 47 pings and 1 of 5 page loads** got through; with it off, 86 of 87 and 8 of 8.
   - Now: the search only runs in a **pairing window** - tap *Pair a new controller* on the controller page; it closes
     after 60 s (15-300, setting) or as soon as a controller connects. A controller paired before still reconnects
     any time with PS (that needs no search). The old always-on "pair" setting is ignored.
2. **Memory: the Python heap grew into the Wi-Fi memory.** MicroPython grows its heap by taking the largest free
   block - with Bluetooth on that was everything the network had left (measured down to 2-4 KB free; the hotspot then
   stops passing packets until the heap shrinks again).
   - Firmware: the heap starts at 80 KB and may only grow while **16 KB stay free for Wi-Fi / Bluetooth** (patch in
     `firmware/micropython-servo-tester.patch`). Both numbers and the Bluetooth task stack can be tuned without
     reflashing (NVS namespace `servotester`: `heapkb` 48-160, `netreskb` 0-64, `btstackkb` 4-12; printed at boot).
     A 100 KB start was tried and was worse (network down to 1-2 KB).
   - App: memory guard - the live stream pauses 3 s at 14 KB Python free; a phone is only disconnected below 6 KB
     (was 14 KB, which dropped phones that were fine); garbage is collected every 8 KB allocated (was 12).
   - Firmware: TCP windows 2 x MSS per connection (was 4 x), Wi-Fi dynamic buffers capped at 16.
   - App: pages are sent **gzip-compressed** (89 KB -> 28 KB; `deploy.ps1` makes the `.gz`): a page load holds the
     radio and memory a third of the time, and loads faster. One reused send buffer instead of 1 KB of garbage per chunk.
   - App: when network memory is low the **live position stream pauses 3 s** (also with a single phone - before, the
     guard only acted with 2 phones). Normal messages (E-STOP, toasts) still go out.
3. **The hotspot re-keyed its WPA2 security about every 60 s**, and each time the client had **~8 s with no
   traffic** (Windows log: "Wireless security stopped" -> "started" every minute; the laptop sometimes left for another
   known network). Same with Bluetooth off; an open (no password) hotspot had 279 of 279 pings and no re-keys.
   - Firmware: the hotspot is pinned to plain WPA2-AES (CCMP) with group re-keying off (`network_wlan.c` in the
     MicroPython patch; boot prints `wifi: hotspot cipher A -> 4, group rekey B -> 0 s`).
4. **"Does not connect": a stale saved password.** A device that saved the hotspot with the old password keeps failing
   ("PSK mismatch" in Windows). Fix on the device: forget the network, join again with the current password.

Diagnostics: the serial `[mem]` line now comes every 10 s with Python live / heap size, network free and its largest
block. Tests: `dev/test_web31.py` (compressed pages, buffer, stream pause) and the pairing-window checks in
`dev/test_pad.py`; all 10 suites pass.

## 3.0.0 (2026-11-15) - PS4 controller

Major version: the **PS4 DualShock 4** drives the joints over Bluetooth, next to the phone app. Guide: `docs/CONTROLLER.md`.

- **New firmware** `firmware/ESP32_SERVO_TESTER_PAD-v1.29.0-romfs-ps4.bin`: MicroPython only speaks Bluetooth Low
  Energy and a DualShock 4 is Bluetooth Classic, so Bluepad32 is built in as a small C module `ds4`. Same flash layout
  as v2 (settings and profiles survive the upgrade); `tools\flash.ps1` uses it by default (`-NoPad` = v2 firmware).
  BTstack's incoming buffer cut from 20 KB to 2 KB (a gamepad needs no audio buffers). Build: `firmware/BUILD.md`.
- **Short path from controller to servo**: Bluetooth task -> latest report -> `pad.py` (one step function, 50 times a
  second) -> `eng.set_value()`. The same limits, Reverse and calibration rules as a phone tap.
- **Buttons**: left stick = lift, L2 / R2 = grip, D-pad = one step, Cross = HOME, OPTIONS = speed / position mode,
  L1 / R1 = slower / faster, SHARE held 1 s = joints on / off, PS = E-STOP. Light bar shows the state, a buzz marks a
  limit.
- **Both stick modes with a toggle** (team's choice): speed (let go = stays) and position (let go = back to neutral;
  it then lets go of the joint, so phone commands are not pulled back).
- **Controller lost = all outputs off** (team's choice): Bluetooth gone or no report for 1 s = E-STOP; nothing moves
  again until SHARE is held. Connecting never switches anything on; buttons held while connecting are ignored.
- **Calibration**: the controller is locked out (purple light) except E-STOP.
- **Controller page** `/pad` (icon in the header, link on the Clamp page): status, battery, pairing on/off, forget,
  mode, speed, dead zone, D-pad step, which joint each stick drives (+ invert). Strict validation: out-of-range values
  are rejected, never clamped. Saved in `pad.json`.
- **Project Clamp v19 profile = the real calibration** downloaded from the board on 2026-11-15: lift factory
  1300..1920, min 1305, neutral 1500, max 1915; grip factory 997..1877, min 1002, neutral 1500, max 1872; both reversed.
- Tests: `dev/test_pad.py` (69 checks with a fake controller, `dev/ds4.py`) - all 9 suites pass.
- **On the real board (2026-11-15):** v3.0.0 boots, Bluepad32 v5.0.0 + BTstack start, `board_check` RESULT OK, the
  calibrated profile is kept and loads at power-on. Memory with Bluetooth running, hotspot up, idle: first image
  17 KB network memory free -> after Wi-Fi static RX buffers 10 -> 5: **30 KB network / 49 KB Python free**.
  Hence 2 phones max while Bluetooth runs. Not yet tested: a real DualShock 4 (pairing, latency), phone + controller
  together on the hardware.

## 2.0.1 (2026-11-13) - calibration really saves, Reverse in calibration, finer Clamp buttons

- **Fix: calibration looked like it did not save.** It did save the joint's limits, but the board was set to load the
  "Project Clamp v19" profile at every power-on, and that profile still had the old limits - so each restart (and
  every *Load profile*) put the old numbers back. Saving a calibration now also updates the profile that is loaded.
  Simulated: calibrate, restart with the boot profile, load the profile again - the new limits stay (`test_calib.py`).
- **Reverse direction in calibration.** If a joint moves the wrong way (lift goes down on UP), tap *Reverse direction*
  on the calibration page. The joint does not move when you tap it; from then on +1 / MAX go the other way. It is saved
  with min and max (and in the loaded profile); Cancel puts it back.
- **Reverse now mirrors around neutral.** Before, Reverse mirrored around the middle of min..max, so with uneven limits
  (grip 1402 / 1500 / 1625) neutral moved to 1527. Now neutral stays neutral and the min end becomes the max end
  exactly. Limits are still stored as the real pulse numbers, so they stay physically safe either way.
- **Clamp page: step per tap is adjustable.** Each joint has *Step* buttons 1 / 2 / 5 / 10 / 20 / 50 us (default 5).
  One tap moves one step, holding repeats it every 120 ms. Remembered on each phone. Before, with travel time 0, one
  step was 25% of the range.

## 2.0.0 (2026-11-11) - one app, values that never change by accident

Version 2 of the **16 Channel Servo Tester** only (nothing else in the repository is re-versioned). It includes the
v1.2.0 rebuild below, which was never released on its own. The standalone Project Clamp Controller app is dropped:
the Clamp add-on inside this app is the only arm controller.

### What changed from v1.x

**Project Clamp v19: full speed in normal use.** Lift and grip travel time is 0 (the servo's own top speed); the hold
buttons then cover the whole range in about half a second and stop on release. Calibration still moves slowly
(80 us/s, 1 / 5 us nudges). Limits unchanged. New screenshots for every v2 screen (`dev/make_screenshots.py`).

**Calibration can change the factory limits (Unlock).** In a calibration, *Unlock factory limits* (confirmed with a
second tap) opens the window to the servo's whole range; an end marked while unlocked becomes the new factory limit
(min / max 5 us inside it). Cancel restores everything. Fixed on the way: every nudge sent a ~300-byte status message,
so holding a nudge button could fill the phone's send queue and the board dropped the phone (cancelling the
calibration); nudges now rely on the live position stream.

**Memory: tested under load on the real board and fixed (after the first 2.0.0 commit).** A 3-phone load test
(`dev/board_soak.py`) on the plain-MicroPython build ran the board out of memory (Python heap down to 8 KB, Wi-Fi /
socket memory down to 376 bytes, page loads failing). Measured: the app's code took ~70 KB of the ~115 KB Python heap.
- **Project firmware** `firmware/ESP32_SERVO_TESTER-v1.29.0-romfs.bin`: MicroPython 1.29.0 + ROMFS. `deploy.ps1` puts
  the compiled app into a 128 KB flash partition and it runs from flash in place (the app then needs ~45 KB of RAM
  instead of ~110 KB). The Python heap starts at 80 KB instead of 56 KB, so it no longer doubles itself into Wi-Fi
  memory. Settings survive a firmware update (`tools\flash.ps1 -SkipErase`).
- A page (re)load no longer builds its ~9 KB of messages at once: each is built when it is sent; only the last 15 log
  lines are sent; `main.py` is two lines (start-up code in `start.py`, also in flash). Each phone's send queue is capped at 8 KB (a phone that falls behind reconnects with fresh data).
  Messages are written without an extra copy. Garbage is collected after every 12 KB allocated.
- Result, normal cold boot with the hotspot up: Python memory 82 KB free (was 44 KB), Wi-Fi / network memory 83 KB
  free (was ~26 KB). A `[mem]` line on the serial console every minute; lowest values in the System panel.
- New guard for the Wi-Fi / network memory (`LOW_IDF`, 8 KB): clean up, and if still low drop the oldest phone
  instead of letting a socket or the driver fail. The system info shows the lowest value seen (`mi`).

**Fixed: typing Max = 1500 gave Home 1500 / Max 2000.** Causes, all confirmed in the code:
- `engine.cfg()` silently dropped **both** min and max when the new set had `min >= max`. With min = home = 1500 and
  max = 2000 (the grip channel), typing max = 1500 was thrown away without a message.
- `engine.cfg()` then clamped Home into min..max, so lowering Max silently moved Home too.
- The page rebuilt a channel card on every channel message, so a half-typed value could vanish.
- The old Clamp page's "apply setup" overwrote min / home / max of joints 0-2.

**Limits are now rock solid.**
- One function changes limits: `limits.set_limits()` (called through `ChannelMixin.change_limits`). Fields are passed
  by name; only the named fields change; values must be whole numbers (text, empty, decimals, negatives, NaN rejected);
  the rule is `factory min <= min <= home <= max <= factory max` with `min < max`. The whole new set is checked first:
  anything wrong = rejected with a readable reason and **nothing** changes. Nothing is ever adjusted to make it fit.
- New per-channel **factory limits** (`fmn` / `fmx`, default = the mode's full range) that typing, presets and
  calibration can never pass. Every pulse is clipped to min..max on every write, trim included.
- New message `lim` with reply `limr` (stored values or the reason). `cfg` can no longer change min / home / max.
- The page sends limits by name, checks whole numbers before sending, shows only the values the board confirms (green
  "Saved on the board", red "Not saved: reason"), and never rebuilds a card while you type in it. Changing the mode asks
  first (it resets the limits to that mode's defaults).
- Saving: write `.tmp`, read it back and compare, keep `.bak`, rename. A failed save rolls the change back. A damaged
  file is restored from `.bak` at start-up and rewritten at once. Old decimal limits (v1.x, the v18 profile) are
  narrowed to whole numbers on load (min rounds up, max rounds down).
- Tests: `dev/test_limits.py` (max alone; every field alone on every channel; 22 kinds of invalid input; power loss
  mid-save; read-back mismatch; damaged file restore) and the same checks on the real board in `dev/board_check.py`.

**Guided calibration** (`/cal?i=N`, Calibrate buttons). Buttons only: the joint goes slowly to its neutral (Home),
you nudge it with +1 / +5 us (tap or hold) and tap "This is the MAX", it returns to neutral, then -1 / -5 us and "This
is the MIN". Each limit is saved 5 us back toward neutral; neutral never changes; the factory window is never
exceeded; a big STOP bar is always visible; Cancel, E-STOP, switching the joint or OUTPUT off, or the phone leaving
restore the old limits. Saved through the same `change_limits` as typing. Test: `dev/test_calib.py`.

**Project Clamp v19 built in.** The add-on ships the profile "Project Clamp v19" (Design B, crab claws): CH2 lift
1300 / 1500 / 1700 us, CH3 grip 1402 / 1500 / 1625 us, factory limits = the same, chosen to stay inside the printed
stops whichever way the servos turn (see docs/CLAMP.md). The Clamp page is rebuilt and much simpler: live view of the
commanded position, big press-and-hold Lift / Grip buttons, HOME, E-STOP, profile load, Calibrate links.

**Security.** First setup forces a new hotspot password (10-63 characters, not the default); until then only E-STOP
works. WPA2 only (the open-network option is removed), the station interface is switched off, at most 3 phones, rate
limit 30 commands/s per phone (burst 60; E-STOP and calibration STOP / Cancel exempt), every message screened (shape,
numbers, channel ids). Holding BOOT for 5 s within 10 s of power-up resets the password. Test: `dev/test_security.py`.

**Easier setup.** `tools\start.ps1`: one command that installs the tools, finds the port, deploys, runs the on-board
check and prints the Wi-Fi name, password, address and next step. It never erases a board unless run with `-Flash`.
Clear messages for a charge-only cable, a missing CP210x / CH340 driver, a busy port or a board that does not answer.

**Runs on the real board.** The bigger v2 code made the ESP32 run out of driver memory while compiling it at boot
("WiFi Out of Memory", "no memory for i2c master bus", OSError -202 / -203). `deploy.ps1` now precompiles the modules to
`.mpy` with mpy-cross 1.29.0.post2 (added to requirements.txt) and removes old `.py` copies; `main.py` starts the
hotspot before loading the app. `app.py` was split (`chmsg.py`) to stay under 25 KB.

### Included from the unreleased v1.2.0 rebuild

**Clamp add-on: the fake emulator is gone**
- The Project Clamp page no longer has a simulated arm, a simulated bottle, or a DEMO / PRACTICE mode. Every control acts on the
  real board; with a joint OFF the slider is disabled and moves refuse to start with a clear message, and when the
  board is not connected or the PCA9685 is missing the page says so and the controls are disabled. The drawing stays as a
  live view of the position the board is commanding. A move aborts if a joint is switched off or E-STOP is pressed.
- The page understands the new `cpart` channel messages (the board sends the 16 channels in four small pieces so a
  fragmented heap cannot make the page hang on "Connecting...").

**Rebuild (v1.2.0): event hub, self-healing, new safety features**
- **Spider-web design.** A change is announced once on a hub (`hub.py`: `hub.emit('ch', [3])`) and everything that cares
  is a subscriber wired in one table (`App.wire()`): saving, telling the phones, profile status, waking the engine and
  the LED. Handlers no longer call save / broadcast / status by hand, so nothing can be forgotten and adding a feature
  means adding one subscriber. Bursts of events are merged (ten slider moves = one broadcast); a failing subscriber
  cannot block the others. The page works the same way: one message bus (`TAPS`) instead of wrapped functions.
- **Nothing polls any more.** The engine, the LED, every phone connection and the E-STOP button sleep until something
  wakes them. With nothing moving the CPU is idle.
- **Indestructible storage.** Every save keeps the previous copy as `.bak`; a half-written or corrupt file is restored
  from it automatically (and logged). Both copies bad: the board starts with defaults instead of crashing.
- **Crash protection.** A watchdog reboots the board if the main loop freezes for 20 s. Background tasks are
  supervised and restarted if they crash. Three crashes in a row at start-up = **safe mode**: outputs OFF, boot
  profile skipped, LED long-short flash, red banner in the page with the last error.
- **Memory guard.** Below 14 KB free RAM the oldest phone connection is dropped; a phone that cannot keep up is cut
  off instead of piling up memory; the Wi-Fi hotspot is restarted if it ever goes down; the PCA9685 driver chip is
  re-initialised when it comes back after a cable or brown-out problem.
- **New features:** Event log (Driver tab, live: boots, E-STOPs, phones joining, driver lost / found, crashes, profile
  actions); hardware **E-STOP on the BOOT button** (setting `btn`, -1 = off); **idle auto-off** (setting `idle`:
  all outputs OFF after N minutes without activity); system panel shows why the board last started and the lowest
  free RAM seen; Driver-tab drawings are only redrawn while that tab is open.
- New test file `dev/test_hub.py` (hub merging and ordering, event log, failsafe, idle, supervisor, low memory,
  backup recovery, safe mode). It also caught and fixed idle auto-off never firing while a phone was connected.

**New: loaded profile + status bar + status LED**
- **The board now knows which profile is loaded** (`act`, saved, survives reboots). Before, loading "Project Clamp v18"
  left you stuck in it with no way out.
- **Status bar** at the top of every tab (Hide / Show button): loaded profile, how many channels are used / calibrated
  / edited since load, driver status, outputs ON, and Save / Revert / Save as / Unload. **Details** lists every channel
  with a status chip (calibrated, edited, ON) and jumps to it.
- **Unload** a profile three ways: *restore* the setup you had before the first load (kept in flash `undo.json`),
  *defaults* (factory channels and driver), or *keep* (just detach, nothing changes). Edits are detected by comparing
  the live setup to the saved profile; a confirm tap protects against discarding edits.
- **Manual profile load / unload now forces all outputs OFF and stops sequences** (a profile can change limits, so
  nothing should move until you switch a channel on). Saving a profile makes it the active one.
- **Driver tab diagrams:** the wiring between the ESP32 and the PCA9685 (SDA, SCL, VCC, GND, OE) and a visual
  board with all 16 channels numbered (CH0-CH15, with name, state and mode; click one to jump to it).
- **Status LED (D2 = GPIO2):** solid = all good (Wi-Fi joined + page connected + driver found); solid with a brief dip =
  all good and an output is ON; slow blink = no device on the hotspot; double blink = device on Wi-Fi but page not
  open; triple fast blink = page open but PCA9685 not found; fast flicker = starting. Settings > Status LED turns it
  off or changes the GPIO. The red PWR LED is hard-wired and cannot be driven.
- New tests: `dev/test_profiles.py`, `dev/test_led.py` (run by `tools\test.ps1`).

**Efficiency (nothing removed).** Measured on the real board, before to after:
- Engine tick with nothing moving: 4.4 ms to 0.6 ms (runs 50 times a second; about 22% of the CPU down to about 3%).
  Outputs are only recomputed when a channel moves, a setting changes (`dirty` flag), or on a 12th-tick safety pass.
- `sysinfo` (sent every 5 s): 102 ms to a few ms. `os.statvfs` on the flash file system was walking the whole disk;
  the free-space figure is now cached for 30 s.
- Profile status (`pstat`, sent on every edit while a profile is loaded): 72 ms to 12 ms (profile normalised once and
  cached; the "undo exists" flash lookup is cached too).
- The status-LED task sleeps until its next blink step instead of waking 20 times a second.

**Developer note:** compiling a large `.py` on the ESP32 can starve the Wi-Fi driver ("WiFi Out of Memory" boot loop).
`app.py` was split (`profiles.py`, `led.py` as mixins); keep each module under about 25 KB.

**New**
- **Squeeze button** (Channels tab): becomes active once at least one channel is switched ON. It condenses every ON
  channel into one full-screen grid that is sized to fit the phone or laptop screen (no scrolling), with a glide
  animation from each card to its tile. Each tile keeps the name, live value, slider and on/off switch.
- **Claw Deck:** when the ON channels are named like the Project Clamp profile (Swivel / Lift / Grip or Claw), Squeeze
  also shows a live arm-and-claws drawing plus Open claws, Grip (70% of travel, never the hard limit) and Home all.
  Browser-only change; no firmware change. Tested in the simulator, not on moving hardware.
- **Fix:** a selected channel card no longer slides over the cards below it (its "selected" class shared a name with the
  sticky selection bar).

## 1.1.0 - add-ons, Project Clamp, friend-ready docs

**New**
- **Add-on system:** self-contained pages in `src/www/addons/<id>/` (`addon.json` + `page.html`), served at `/a/<id>`,
  listed on the Channels tab and in Profiles, deletable from the app, restored by redeploying. An add-on can ship a
  profile that is installed once.
- **Project Clamp v18 add-on:** live emulator (side and top view) for the clamp arm, practice mode, two-tap confirm
  before a joint goes live, one-tap moves (home, ready, pick up bottle, put down), calibration for servo range and
  claw type, and "Apply to board" / "Save as profile".
- **Documentation set:** getting started, wiring (with diagram), user guide, Clamp guide, troubleshooting, developer notes.
  Screenshots are generated by `dev/make_screenshots.py`.
- **Friend-proof tools:** `install.ps1` does everything, the scripts auto-detect the board's COM port
  (`ports.ps1` lists them), `flash.ps1 -ManualBoot` for boards without auto-reset, `-Baud` option, clear
  error messages that point to the troubleshooting guide, `sim.ps1` and `test.ps1`, `setup.ps1 -Dev`.
- `dev/board_check.py`: a check that runs on the board itself (compile, add-on scan, seeding, free memory).

**Changed**
- `deploy.ps1` creates nested folders on the board, stops with a message if any file fails to copy, and
  prints how to connect.
- Board notes no longer record device-specific identifiers.

**Verified**
- Simulator tests pass (`tools\test.ps1`). Files deployed to a real ESP32 and `board_check.py` reports OK
  (MicroPython 1.29.0, add-on found and seeded, deleting and redeploying the add-on works).
- Not yet verified: servo motion with real loads, a real phone over the board's Wi-Fi, macOS and Linux flashing.

## 1.0.0 - 16 Channel Servo Tester

- ESP32 MicroPython firmware: own Wi-Fi hotspot, captive portal, async HTTP + WebSocket server, 20 ms engine.
- PCA9685 driver and phone web app: 16 channels, modes (servo / PWM / raw / digital), limits, trim, travel time,
  reverse, angle calibration, sweeps, sync groups, scenes and sequences, profiles, presets, driver and Wi-Fi settings,
  failsafe, backup and restore, master OUTPUT and E-STOP. Everything powers up off.
- Windows tools for flashing MicroPython and copying the app; simulator and end-to-end self-test.
