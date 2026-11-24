# Features

Every feature of the 16 Channel Servo Tester 4.0.0, grouped by area. **Since** is the version that brought it (or last
changed it); the [changelog](../CHANGELOG.md) has the details. Where to find it: **App** = the main page
(`http://192.168.4.1/`), **Cal** = calibration page, **Pad** = controller page (`/pad`), **Clamp** = Project Clamp page
(`/a/clamp`), **Board** = automatic, nothing to tap.

```mermaid
mindmap
  root((16 Channel<br/>Servo Tester))
    Safety
      Starts OFF
      E-STOP everywhere
      Controller lost = all off
      Failsafe and idle
    Channels
      16 channels, 4 modes
      Trim, travel time, angle
      Presets
    Limits and calibration
      Min Home Max as one set
      Guided calibration
      Set HOME here
      Reverse, unlock
    Motion
      Sync groups
      Scenes and sequences
      Same speed both sides
    PS4 controller
      5 speeds
      Rumble at limits
      Glide to HOME
      Light bar colours
    Wi-Fi and web
      Own hotspot and password
      Compressed pages
      No drops
    Storage
      Profiles, boot profile
      Safe saves, backup
```

## Safety

| Feature | Where | Since |
|---|---|---|
| Everything powers up OFF; a joint moves only with its own switch **and** the master OUTPUT on | Board | 1.0 |
| E-STOP on every page (always visible), never rate-limited | App, Cal, Pad, Clamp | 1.0 |
| Board's BOOT button works as a hardware E-STOP (GPIO setting) | Board | 2.0 |
| Every pulse clipped to the joint's min..max, trim included | Board | 1.0 |
| Failsafe: all off when no phone (or live controller) for N seconds | App > Driver | 1.0 |
| Idle auto-off after N minutes without a change | App > Driver | 2.0 |
| Controller E-STOP on the PS button (works also during calibration) | Controller | 3.0 |
| Controller lost (out of range, battery, 1 s without signal) = all outputs off | Board | 3.0 |
| After an E-STOP or a lost controller, joints stay off until SHARE is held 1 s | Controller | 3.0 |
| Light bar **blinks red** when the driver board is missing or the board is in safe mode | Controller | 3.7 |

## Channels

| Feature | Where | Since |
|---|---|---|
| 16 channels, modes servo (&micro;s), PWM %, raw 12-bit counts, digital on/off | App | 1.0 |
| Live gauge, slider, fine steps (&plusmn;1/10), exact entry, name | App | 1.0 |
| Trim, travel time (speed), phase delay, angle calibration (show degrees) | App | 1.0 |
| Presets: SG90, MG996R, digital 333 Hz, ESC, LED dimmer, relay, raw - and your own | App | 1.0 |
| ESC calibration (max for 4 s, then min) | App | 1.0 |
| Units: &micro;s, degrees or percent | App > Driver | 1.0 |

## Limits and calibration

| Feature | Where | Since |
|---|---|---|
| Min / Home / Max changed by name, whole numbers, checked as one set (`factory min <= min <= home <= max <= factory max`), saved all-or-nothing, refused with a reason | App | 2.0 |
| The page shows only what the board confirmed | App | 2.0 |
| Guided calibration: slow move to neutral, nudge &plusmn;1 / &plusmn;5 &micro;s, *This is the MAX / MIN* (saved 5 &micro;s inside) | Cal | 2.0 |
| Unlock factory limits (double confirmation), Cancel restores everything | Cal | 2.0 |
| Calibration saves into the loaded profile too (survives a reboot) | Cal | 2.0.1 |
| Reverse direction inside the calibration, without moving the joint | Cal | 2.0.1 |
| **Set HOME here** + *Save the new HOME* (min and max kept) | Cal | 3.2 |
| Changing Home on a reversed joint no longer moves the joint | App, Cal | 3.2 |

## Motion

| Feature | Where | Since |
|---|---|---|
| Sync groups: channels move together by % of travel, mirrored, with sweeps and auto-sweep | App > Sync | 1.0 |
| Scenes (saved poses) and sequences with transition and hold times | App > Scenes | 1.0 |
| Reversed joints keep the **same real speed on both sides of home** (setting *Movement*) | App > Driver | 3.3 |

## PS4 controller

| Feature | Where | Since |
|---|---|---|
| DualShock 4 over Bluetooth Classic, built into the firmware | Board | 3.0 |
| Left stick = lift, L2 / R2 = grip, right stick = any channel; mapping and invert per stick | Pad | 3.0 |
| Speed mode (stick = speed) or position mode (stick = place); OPTIONS switches | Controller | 3.0 |
| Pairing window (search only when asked, closes on connect) - keeps Wi-Fi fast | Pad | 3.1 |
| Joints ON by themselves at the first connection after power-up - no phone needed | Pad | 3.2 |
| Rumble for as long as you push into a limit (also when already there) | Controller | 3.2 |
| &#x2715; glides to HOME at a set speed (1-20 s per full travel); a stick takes the joint back | Pad | 3.2 |
| D-pad &uarr; / &darr; change the speed (like R1 / L1); &larr; / &rarr; step the grip | Controller | 3.4 |
| **5 speed levels**, each full-sweep time editable (0.1-60 s, stored in 20 bytes) | Pad | 3.5 |
| Light bar shows the speed: blue, cyan, green, yellow, **red = very fast** | Controller | 3.6 |
| **Button assignment**: any function on any button (one function per button, taken button freed, E-STOP always keeps one, reset to defaults) | Pad | 4.0 |
| **Four couplers** (right, left, front, back) on free channels, default CH4-CH7, editable; a button moves one to its other end | Pad | 4.0 |
| **Record / play**: Record button saves the arm path with its timing as *Rec 1, Rec 2 ...*; rename, play, delete on the page | Pad | 4.0 |
| Recordings: one small file each, unlimited by count (flash only), refused with rumble + message when flash is low | Board | 4.0 |
| Playback eases to the first pose, replays at the original timing, stops on any Play button, E-STOP, controller lost or joint off | Controller | 4.0 |

## Wi-Fi and web app

| Feature | Where | Since |
|---|---|---|
| Own hotspot, captive portal, `http://192.168.4.1/` | Board | 1.0 |
| First setup forces your own WPA2 password (10+ characters) | App | 2.0 |
| At most 3 phones (2 with Bluetooth on), rate-limited commands, every input checked | Board | 2.0 |
| Pages sent gzip-compressed (89 KB app -> 28 KB) | Board | 3.1 |
| Hotspot pinned to WPA2-AES without periodic re-keying (fixed drops every ~60 s) | Firmware | 3.1 |
| Live stream pauses for 3 s instead of dropping a phone when memory is low | Board | 3.1 |
| Add-on pages (separate, deletable) - Project Clamp v19 built in | App, Clamp | 1.1 |

## Storage and reliability

| Feature | Where | Since |
|---|---|---|
| Profiles: whole setups on the board; one loads at power-up; backup and restore of settings, channels, profiles, scenes, sequences, presets (not the controller settings or recordings) | App > Profiles | 1.0 |
| Profile shows what changed since loading; unload three ways; loading switches all outputs off first | App > Profiles | 2.0 |
| Event log (boots, E-STOPs, phones, driver lost / found, crashes, profile actions) | App > Driver | 2.0 |
| Every save written to a temp file, read back, compared, swapped; damaged file restored from `.bak` | Board | 2.0 |
| Watchdog, crash counter, safe mode after 3 crashes, memory guard, `[mem]` log | Board | 2.0 |
| App code runs from flash (ROMFS) - more free memory | Firmware | 2.0 |
| Heap may only grow while 16 KB stay free for Wi-Fi / Bluetooth; tunable without reflashing (NVS) | Firmware | 3.1 |
| Backup download of everything (`/api/export`) streams item by item | App > Driver | 3.2 |
