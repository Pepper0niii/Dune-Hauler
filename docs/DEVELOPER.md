# Developer notes

For contributors, for us coming back months later, and for anyone picking the project up later.
Read this first, then the code. Last updated for version **4.0.0** (the `VERSION` constant in `app.py`).
Diagrams of everything below: [ARCHITECTURE.md](ARCHITECTURE.md). Line counts per file: [STATS.md](STATS.md#code-map).
Feature list: [FEATURES.md](FEATURES.md). Releases and firmware per release: [VERSIONS.md](VERSIONS.md).

## One-paragraph summary

An ESP32 running **MicroPython** creates a Wi-Fi access point (`192.168.4.1`), runs a hand-written **async HTTP +
WebSocket server** and a **captive-portal DNS**, and drives a **PCA9685** over I2C. A **20 ms engine loop** computes
each channel's output (slew limits, sweeps, scenes, sync groups) and writes only changed channels. The UI is **one
self-contained HTML file**. Settings live as JSON in the board's `/data`. The same Python files also run under
**CPython** on a PC (the simulator), which is how almost everything is tested without hardware. Since v3 the
firmware also carries **Bluepad32** as a small C module (`ds4`), and `pad.py` turns a **PS4 DualShock 4** into the same
calls a phone makes.

## Repository map

```
README.md                      landing page (keep it short; details live in docs/)
CHANGELOG.md                   user-visible changes per version
requirements.txt               esptool, mpremote, mpy-cross 1.29.0.post2 (what a user needs)
requirements-dev.txt           + websockets, playwright (simulator, tests, screenshots)
tools/                         Windows PowerShell scripts: start (the one command) install setup flash deploy repl ports sim test (+ _common.ps1);
                               stats.py draws the charts and writes docs/STATS.md (see tools/README.md)
docs/                          guides (index: docs/README.md); docs/img: screenshots (generated), stats-*.svg (stats.py), wiring.svg (hand-drawn)
firmware/                      flashable images, board definitions, MicroPython + BTstack patches, usermod/ds4 (controller), BUILD.md
16-channel-servo-tester/
  README.md                    project-level readme (short; links to ../docs)
  src/                         what is copied to the board (deploy.ps1 compiles every .py except main.py to .mpy)
    main.py                    two lines: puts /rom first in sys.path and calls start.go() (nothing compiled at boot)
    start.py                   boot: starts the Wi-Fi AP FIRST, then loads App; watchdog, crash counter, BOOT-hold reset
    app.py                     App class: state, hub wiring, add-ons, driver/settings/backup handlers, persistence glue
    chmsg.py                   ChannelMixin: channel / scene / sequence / preset handlers and m_lim + change_limits
    limits.py                  THE limits rule: set_limits (by name, whole numbers, all-or-nothing), repair, reset
    calib.py                   CalibMixin: guided calibration (cal_* messages), factory window, restore on abort
    sec.py                     SecMixin: first-setup password lock, screen() / allow() / page_for(), rate limit
    guard.py                   GuardMixin: house loop (save debounce, failsafe, idle, recovery, memory guard), BOOT E-STOP
    hub.py                     the event hub (emit / on / merged flush)
    profiles.py                ProfileMixin: active profile (`act`), prof_status/pstat, load/unload/save/revert
    led.py                     LedMixin: status-LED pattern for D2 (GPIO2) from Wi-Fi / page / driver / output state
    pad.py                     PadMixin (v3): PS4 controller - pad_loop 50/s, sticks, buttons, 5 speeds, rumble, light bar
    padmap.py                  PadMapMixin (v4.0): button -> function map (one function per button), the four couplers, Play ids
    rec.py                     RecMixin (v4.0): record / play, one rec<N>.json per recording, only the active one in RAM
    engine.py                  real-time model: channels, slew, sweeps, groups, counts calculation, presets
    pca9685.py                 driver for the chip (registers, prescale, all-off, sleep, reset)
    server.py                  HTTP routes, WebSocket framing, static files, /a/<id> add-on pages
    store.py                   atomic JSON persistence in /data, debounced writes
    util.py                    helpers that differ between MicroPython and CPython
    www/index.html             the whole web app (HTML + CSS + JS in one file)
    www/cal.html               guided calibration page (/cal?i=N), incl. Set HOME here
    www/pad.html               PS4 controller page (/pad): status, pairing window, speeds, mapping
    www/setup.html             first-setup password page (served for every page while the board is locked)
    www/addons/<id>/           add-ons: addon.json + page.html (clamp = Project Clamp v19)
  dev/
    sim.py                     CPython host: fake I2C/PCA9685, serves the app on http://localhost:8080
    ds4.py                     fake 'ds4' module (the firmware's controller API) for the simulator and test_pad.py
    selftest.py                end-to-end test of the engine/protocol through the simulator
    test_addons.py             tests add-on seeding / serving / deleting on a copy of www
    test_profiles.py           tests active profile, modified detection, unload modes, persistence
    test_led.py                tests the status-LED states and that the pin is driven
    test_hub.py                hub merging/order, event log, failsafe, idle, supervisor, low memory, backup, safe mode
    test_limits.py             v2 limits: max alone, every field alone, invalid input, power loss mid-save, .bak restore
    test_calib.py              guided calibration: neutral start, nudges, marks, save, cancel/abort restore, dead-man
    test_security.py           setup lock, password rules, 3-phone limit, rate limit, input screening, BOOT reset
    test_pad.py                PS4 controller with the fake ds4: every button, speeds, rumble, light bar, auto-arm, safety
    test_web31.py              gzip pages, one reused send buffer, live-stream pause on low network memory
    padtest.py                 shared helpers for the three v4.0 suites (fake phone, app with the v19 limits, press / run)
    test_assign.py             button assignment: default map, one function per button, E-STOP kept, reset, restart
    test_coupler.py            four couplers: own channel only, min <-> max from calibration, E-STOP, channel edits
    test_rec.py                record / play: order and timing, 20 recordings, RAM flat, low flash, caps, every stop condition
    shot_pad.py                390 px screenshot of /pad (+ --ui: clicks through the page and prints PASS / FAIL)
    board_soak.py              load test that runs ON the board (3 fake phones over 127.0.0.1)
    make_screenshots.py        builds a demo setup and writes docs/img/*.png (Playwright + Chrome)
    board_check.py             runs ON the ESP via mpremote: import, add-on scan, limits on real flash, free RAM/flash
```

## Setup for development

```powershell
powershell -ExecutionPolicy Bypass -File .\tools\setup.ps1 -Dev     # venv + dev requirements
powershell -ExecutionPolicy Bypass -File .\tools\sim.ps1            # simulator on http://localhost:8080
powershell -ExecutionPolicy Bypass -File .\tools\test.ps1           # selftest + add-on tests
```

Screenshots (needs Chrome installed, ports 8101/8102 free):

```powershell
.venv\Scripts\python 16-channel-servo-tester\dev\make_screenshots.py
```

On the real board (connected, `deploy.ps1` already run):

```powershell
.venv\Scripts\mpremote connect COM5 run 16-channel-servo-tester\dev\board_check.py
```

It must end with `RESULT  : OK`. It prints MicroPython version, add-ons found, profiles, free RAM and flash, and runs
the limits checks on the real flash (one channel is changed, checked and put back exactly as it was).
`tools\start.ps1 -Port COM5` runs deploy + board_check in one go (it never flashes/erases unless given `-Flash`).

**Firmware:** the board runs the project firmware `firmware/ESP32_SERVO_TESTER_PAD-v1.29.0-romfs-ps4.bin` (v3:
MicroPython 1.29.0 + ROMFS + Bluepad32 `ds4` module; 80 KB starting Python heap that may only grow while 16 KB stay
free for Wi-Fi / Bluetooth; hotspot pinned to WPA2-AES without group re-keying; recipe in `firmware/BUILD.md`). The v2
image without Bluetooth is `ESP32_SERVO_TESTER-v1.29.0-romfs.bin` (`flash.ps1 -NoPad`). Flash it with
`tools\flash.ps1` (`-SkipErase` keeps `/data`; `-ManualBoot` for this board: hold BOOT, tap EN, release BOOT). If a
flash keeps stopping part-way ("No more data to read from the serial port"), the board is resetting during the write:
unplug servo power, use a short cable without a hub. Python changes never need a new firmware.

**Deploying:** `deploy.ps1` compiles every `src/*.py` except `main.py` with `mpy-cross -march=xtensawin` into
`%TEMP%\16-channel-servo-tester-mpy`. With the project firmware it writes them into the 128 KB `romfs` partition
(`mpremote romfs deploy`), where they run from flash in place, and removes any `.py` / `.mpy` copies of them from the
file system; `main.py` mounts `/rom` first in `sys.path` and prints "app code runs from flash (romfs)". On stock
MicroPython it copies the `.mpy` files to the file system instead (works, much less free RAM). Then `www/` and
`main.py`, then it clears `data/crash.json` and resets. Every mpremote call is retried 3 times.

**Load test on the real board:** `mpremote connect COM5 run 16-channel-servo-tester/dev/board_soak.py` starts the real
app and 3 WebSocket "phones" over the board's own network stack (127.0.0.1) for 3 minutes: sliders 8/s each, a full
page reload every ~5 s each, limit changes saved to flash, the 89 KB page downloaded every 15 s. It reports the lowest
free memory of both heaps and the app's own guard log, then restores `/data` and restarts the board. (Each fake phone
costs the board TWO sockets, so it is harsher than real phones.)

## Runtime model

- **Engine loop** (`App.loop`, 20 ms): `engine.step()` moves each channel's current value toward its target at the
  channel's speed (`tt` = seconds for the full range), applies sweeps and group offsets, and calls `write()` only when
  a channel's counts signature changed.
- **Channels** are dicts (see `new_channel` in `engine.py`): `m` mode, `mn/mx/c` min, max, home, `fmn/fmx` factory
  limits, `v` value, `tt`
  travel time, `rv` reverse, `tr` trim, `a0/a1/sa` angle calibration, `ph` phase delay, `g/gi` sync group / inverted,
  `sw*` sweep, `en` enabled. Modes: servo (us), pwm (%), raw (counts), dig.
- **Safety rules (do not weaken):** everything is OFF after boot (`boot_state` forces `en=False`); output needs the
  master switch **and** the channel switch; values are always clamped to `mn..mx` and `Engine.counts()` clips every
  pulse (trim included) to `mn..mx` again; failsafe acts like E-STOP when no client is connected for `fs` seconds
  while any channel is on; E-STOP is never locked or rate limited.
- **Limits rule (v2):** `mn`, `c`, `mx`, `fmn`, `fmx` change ONLY through `limits.set_limits()`, reached from the
  phone via `ChannelMixin.change_limits()` (message `lim`) and from calibration via the same function. Fields by name,
  whole numbers only (`limits.to_int`), `fmn <= mn <= c <= mx <= fmx` and `mn < mx`, whole set validated first, never
  adjusts another field. `change_limits` saves `channels` at once and rolls back if the save fails. They are not in
  `CH_SCHEMA`, so `cfg` / `cfgm` cannot touch them; a mode change calls `limits.reset()` (mode defaults); channels from
  flash, profiles or imports go through `limits.repair()` (decimals narrowed inward; a broken set -> mode defaults + log).
- **Security (v2, `sec.py`):** `Server` calls `app.screen(cl, m)` on every frame (object with a short string `t`,
  finite numbers for `set`/`setp`, password rules for `drv.pw`); `App.on_msg` calls `allow(cl, t)` (rate limit 30/s,
  burst 60, `estop` / `cal_stop` / `cal_cancel` exempt; while `pwok` is False only hello/ping/sys/estop/master-off/setpw);
  `server.route` asks `page_for(path)` first (`setup.html` while locked, `/cal`). The simulator and tests skip the
  lock via `SimHw.locked = False` (run `dev/sim.py --lock` to see it); on the board `Hw` has no `locked`, so it applies.
- **Persistence:** `store.py` writes JSON files under `/data` (`settings.json`, `channels.json`, `scenes.json`, `seqs.json`,
  `profiles.json`, `presets.json`, `pad.json` (controller, v3; v4.0 adds `bm`, `cp` only when not default), `rec<N>.json` (one per recording, v4.0), `undo.json` and the add-on `seeded.json` list) atomically (write `.tmp`, read it back and compare with `store.same()`, keep `.bak`, rename) and debounced, because flash writes are slow. Use
  `mark(name)` then let it flush, or `save_now(name)` for things that must survive an immediate power cut.
- **Memory (measured on our board, v2.0.0 final: project firmware + ROMFS + 80 KB heap + GC every 12 KB):**
  normal cold boot, idle with the hotspot up: Python heap **82 KB free**, Wi-Fi / network (ESP-IDF) memory **83 KB
  free** (the serial console prints a `[mem]` line every minute; the System panel shows the lowest values seen).
  The app needs ~45 KB of Python heap (its code runs from flash). Before these fixes: 44 KB / ~26 KB, and a 3-phone
  load test ran it out of memory. Under the harsh `board_soak.py` load the Python heap never fell below 35 KB free;
  the network-memory guard dropped a phone at 5-7 KB instead of failing (that test's own set-up uses ~60 KB of
  network memory, so it reads much lower than the real app).
- **Memory in v3 (Bluetooth on, measured 2026-11-15):** network (ESP-IDF) memory free: 99 KB at boot without the app,
  62 KB with the hotspot, 32 KB with Bluetooth. Under a 2-phone load the app's Python live data is 67-69 KB in an
  80-86 KB heap, network free 17-24 KB. Heap start and the network reserve are NVS settings (`heapkb`, `netreskb`,
  `btstackkb`, see `firmware/BUILD.md`). Keep new features small: settings in an existing JSON file, no new module
  unless it is unavoidable (the five controller speed times cost 20 bytes).
- **Memory rules learned the hard way:** never let the board compile the app (ship .mpy in ROMFS; `main.py` is two
  lines); do not use the docs' `gc.threshold(mem_free//4 + mem_alloc)` formula (it let ~70 KB of garbage pile up, and
  a full heap grows by taking a big block of Wi-Fi memory for good); build big replies lazily (`Client.later`).

## Verified / not verified (v4.0.0, 2026-11-24)

4.0.0 (button assignment, couplers, recordings): `tools\test.ps1` passes all 13 suites (565 PASS lines); `dev/shot_pad.py
--ui` clicks through the /pad page at 390 px (assign, taken button, E-STOP, coupler channel, rename, delete, play, reset).
Compiled with the board's own `mpy-cross` (1.29): `padmap` 3,008 bytes, `rec` 6,228 bytes; all modules together 73,825 bytes
of the 131,072-byte ROMFS partition (source files: `padmap.py` 6.1 KB, `rec.py` 14.4 KB, `pad.py` 21.5 KB, all under the 25 KB rule).
**No board was connected, so 4.0.0 was not deployed and `board_check.py` was not run on hardware** (its new lines were run
on CPython with MicroPython calls faked: typical recording 251 bytes for 14 poses over 8 s). Not covered: a real pad
press, a servo moving, flash wear / real free space, and the Wi-Fi memory with 20+ recordings. Known gaps (not built, not
in the 4.0 brief): the backup download (`/api/export`) does not contain `pad.json` (button map, coupler channels, speeds)
or the recordings, and `Factory reset` (`store.wipe`) deletes both. Rules kept: app-only,
no new settings file (`bm` and `cp` live in `pad.json`, written only when they differ from the default), a phone's
queue holds 8192 bytes so long lists are built with `Client.later` (`App.bcl`). Everything below is the 3.7.0 handoff.

## Verified / not verified (v3.7.0, 2026-11-16)

Verified:
- `tools\test.ps1`: all 10 suites pass (415 checks), after every change.
- Real board (COM5, CH340, project firmware with Bluetooth): every version 3.0-3.7 deployed, `board_check.py` ends
  `RESULT : OK`, and the saved profiles were byte-identical before and after each update.
- Wi-Fi on the real board, measured with a second (USB) Wi-Fi card on the laptop as two phones: 3.0 lost most
  traffic while the controller search ran and had an 8 s outage every ~60 s (Windows log: WPA2 "security stopped /
  started"); 3.1 final: 0 WebSocket drops, 233 / 233 pings, 20 / 20 pages in 240 s with Bluetooth on. Tools in the
  our `backup\` folder (not in git): `run_probe.ps1`, `probe.py`, `rekey_test.ps1`, `wifitool.py`.
- We drive the Project Clamp v19 arm with the DualShock 4 and reported 3.2 working by hand ("the app is
  perfect"). The 3.3-3.7 controller features (even speed, D-pad speed, 5 speeds, colours, blinking red) are covered by
  `test_pad.py` and deployed with `board_check.py` OK, but not yet confirmed by hand.
- Backup download (`/api/export`) complete and valid JSON on the board (3.2).

Not verified:
- A long (hours) soak with real phones; a 3.3+ Wi-Fi load test (the USB Wi-Fi card was unplugged; 3.3-3.7 changed only
  the app, not the network code).
- macOS / Linux flashing and deploy.
- Calibration nudges on a reversed joint still step in value units, not real microseconds (unlike the controller
  since 3.3): on a joint whose home is far from the middle, "+1 us" moves more or less than 1 real us.

### Earlier handoff (2026-11-11, v2.0.0 incl. the memory work)

Verified:
- `tools\test.ps1`: all 8 test files pass (limits a-d, selftest, add-ons, profiles, LED, hub, calibration, security).
- Real board (COM5, CH340, MicroPython 1.29.0): `tools\start.ps1 -Port COM5` deploys and `board_check.py` ends
  `RESULT : OK` incl. the limits checks on real flash (max alone, invalid rejected, file restored). 5/5 cold boots OK.
- Browser (Chrome via Playwright against the simulator): limit fields (the max-1500 bug case is rejected with a
  message, decimals not sent, values beyond factory rejected), the calibration walk-through (neutral kept, max/min
  saved 5 us back), the Clamp v19 page buttons and E-STOP.

Not verified:
- Nothing on a real phone over the real hotspot (the laptop's Wi-Fi adapter cannot hold the hotspot reliably).
- Real servo motion and the real turning direction of the v19 lift / grip servos (calibrate first).
- The PCA9685 answered on only 1 of 5 boots in the last check (`hw_init: OSError(19)` = no I2C device at 0x40):
  check the SDA/SCL wiring and the driver board's power. The app stays up and shows "driver missing" when it is absent.
- The first-setup password page and BOOT-hold recovery on the real board (tested in the simulator only).

## Button map, couplers and recordings (v4.0)

**Button map** (`padmap.py`). The 15 buttons (cross, circle, square, triangle, l1, r1, l3, r3, up, down, right, left,
ps, share, options) are folded into one bit mask each pad step. `pad['bm']` maps button -> function id: `estop`, `joints`,
`home`, `mode`, `slower`, `faster`, `gm`, `gp` (grip step), `cr cl cf cb` (couplers), `rec`, and `p<N>` (play recording N).
One function per button, a function may be on several buttons. `pad_assign` refuses to remove the last `estop`; taking a
button frees its old function and returns the message the page shows. `bm` and `cp` are validated in `pad_clean`
(`bm_ok`: names, known functions, `estop` present) and are **written to `pad.json` only when they differ from the
default** (`pad_save`), so an untouched board's file is byte-identical to 3.7. `pad_msg` leaves them out (the phone gets
them in `padfn`), which keeps the status message small.

**Couplers.** `pad['cp']` = four channels (right, left, front, back; -1 = none), default `[3, 4, 5, 6]` = CH4-CH7. A coupler
press moves only its own channel (`eng.set_value(i, ..., False)`: no sync-group mates) to its min if it is above the
middle, else to its max. The four channels are switched on with the joints (`pad_arm`).

**Recordings** (`rec.py`). File `/data/rec<N>.json` = `{"n": name, "j": [channels], "d": [t, v1.., t, v1..]}`; `t` is 10 ms
since the previous point, `v` is value x10 as the change from the previous point (first row absolute). A change of the
joints is kept at most every 100 ms; after a pause the old pose is held until just before the move. Caps: 400 points or
5 minutes. Flash guard: a recording only starts with `RESERVE (24576) + MAX_FILE (12288)` bytes free and is only saved with
`RESERVE + BLOCK x blocks` free (LittleFS takes whole 4096-byte blocks). Only the active recording is in RAM (`array('i')`).
Recorder states `rr['m']`: `''`, `rec`, `ease` (glide to the first pose at the HOME speed), `play` (linear interpolation, original
timing). `rec_step` runs first in every `pad_step` and stops everything when the controller is lost, E-STOP is on, a
calibration runs or a joint is off. Rumble codes: start (100,180), saved / stopped (250,200), cap (500,255), refused
(500,120), small refusal (300,120). Names: `rec_init`, `recs = {N: [name, bytes, seconds]}`; `self.rc` is the reset
cause, do not reuse it.

**Messages.** Long lists (`padfn`, `recs`) are sent with `Client.later` (`App.bcl` for all phones): a phone's queue holds
8192 bytes and a bigger frame drops the phone, so a list that grows with the number of recordings must be built when its turn comes.

## WebSocket protocol

One socket at `/ws` (the server accepts any path that starts with `/ws`). Messages are JSON objects. **Client to board:** `{"t": "<name>", ...}`. The board dispatches to
`App.m_<name>(client, msg)` (`getattr(self, 'm_' + t)`), so adding a message means adding a method.

Current messages (see `def m_` in `app.py`, `chmsg.py`, `profiles.py`, `calib.py`, `sec.py` for the fields of each):

| Area | Messages |
|---|---|
| session | `hello`, `ping`, `sys` |
| channels | `set`, `setp`, `en`, `center`, `cfg`, `cfgm` (no limits), `reset_ch`, `sweep`, `esccal` |
| limits | `lim` `{i, d: {mn / c / mx: int}, q}` -> reply `limr` `{q, i, ok, e, v: {fmn, mn, c, mx, fmx}}` |
| calibration | `cal_start {i}`, `cal_nudge {d: -5..5, not 0}`, `cal_mark`, `cal_sethome` (v3.2), `cal_save` (also saves a new home alone), `cal_cancel`, `cal_stop`, `cal_home`, `cal_side {s}`, `cal_rev`, `cal_unlock {ok}`, `cal_hold`, `cal_q`; status broadcast `cal` `{i, phase, lo, hi, home, v, ...}` |
| controller (v3) | `pad_q`, `pad_cfg {d: {on, mode, lvl 0-4, sp [5 x 1-600 tenths of s], dz, st, hs, arm, pwin, ls/tr/rs, lsi/tri/rsi, cp [4 x -1..15]}}`, `pad_pair {on}`, `pad_forget`; broadcast `pad` `{con, name, bat, fw, pair (s left), p: settings, rec / rn only while recording or playing}` |
| buttons, recordings (v4.0) | `pad_btn {b, f}` (button name, function id or "" = none; a refusal comes back as a `toast`), `pad_btnreset`, `rec_play {id}`, `rec_ren {id, n}`, `rec_del {id}`; answers `padfn` `{f: [[id, label]], b: [[button, label]], bm, cp}` and `recs` `{l: [[id, name, bytes, seconds]], free, res}` (sent to a phone with `pad_q`, broadcast after a change) |
| security | `setpw {pw, pw2}` -> `setpw {ok, e}` then reboot |
| safety | `master`, `estop` |
| driver | `drv`, `sleep`, `swrst`, `reinit`, `scan`, `reboot`, `factory` |
| scenes | `scene_save`, `scene_load`, `scene_del`, `seq_save`, `seq_del`, `seq_play`, `seq_stop` |
| profiles / presets | `prof_save`, `prof_load`, `prof_del`, `prof_boot`, `preset_save`, `preset_apply`, `preset_del` |
| add-ons | `addon_del` |

**Board to clients** (broadcast with `bc`, or a reply to one client), by `t`: `full` (everything, sent in answer to
`hello`), `ch` / `chs` (channel config, one or all), `s` (settings), `live` (current positions, streamed while
something changes), `ens` (enable flags), `master` (output switch), `lists` (scenes, sequences, profiles, presets,
add-ons), `pstat` (loaded profile `act`, modified channels `mod`, driver diff `dm`, `undo` available), `sys` (memory,
uptime, clients, `led` pattern name, `wl` Wi-Fi devices joined), `scan` (I2C scan result), `toast` (a message to show),
`cpart` (4 channels at offset `o`: the 16 channels always travel as four small messages), `limr`, `cal`, `logs`. Driver status rides
inside `full`. Values are rounded to keep frames small.

Because the protocol is a thin RPC over method names, the **add-on pages use the same socket**: they open `/ws`, send
`hello`, and call the same messages. Nothing is private to the main page.

## Add-ons

An add-on is a folder `16-channel-servo-tester/src/www/addons/<id>/`:

- `addon.json`: `title`, `desc`, `ver`, `page` (default true), `profile` (profile name), and optional
  `profile_data` (the full profile, same shape `profile_snapshot` produces).
- `page.html`: a normal self-contained page, served at `/a/<id>`. It should include a link back to `/`.

Behaviour (`app.py`: `scan_addons`, `m_addon_del`):

1. At boot each folder with a readable `addon.json` is listed (`lists.addons`; shown on the Channels banner and the
   Profiles tab).
2. If it ships `profile_data` and its profile name is **not** in the `seeded` list, the profile is installed **once**
   and the name is added to `seeded`. Later edits to that profile by the user are never overwritten.
3. `addon_del` removes the folder (files, then folder), the profile it installed, any boot reference to it, and the
   `seeded` entry, so a redeploy installs it fresh.
4. Folder ids are sanitised (`safe_id`); `/a/<id>` for a missing folder returns 404 "add-on not installed".

To create one: copy `addons/clamp`, change the JSON and page, run `tools\deploy.ps1` (it creates sub-folders on the
board), test with the simulator (`dev/test_addons.py` shows how). Keep the page's JS independent of the main page.

## MicroPython pitfalls (all of these have bitten this project)

- **Keep each `.py` module small (under about 25 KB)** and split big classes into mixins (`profiles.py`, `led.py`,
  `chmsg.py`, `calib.py`, `sec.py`).
- **Never let the board compile the app (v2 lesson).** With ~100 KB of Python, compiling at boot grew the Python heap
  into the memory the ESP-IDF drivers need: `WiFi Out of Memory`, `no memory for i2c master bus`,
  `lwip ... out of memory`, `OSError: -202 / -203`, Guru-meditation aborts. Importing module by module with
  `gc.collect()` did not help. Fix: ship `.mpy` (mpy-cross version must match the board's MicroPython: 1.29 ->
  `mpy-cross==1.29.0.post2`), which `deploy.ps1` does. Do not copy `.py` files to the board by hand.
- **Start Wi-Fi before importing the app.** `main.py` (`early_wifi`) reads `settings.json` itself and brings the AP up
  first, so the driver gets its memory while it is free; `Hw.wifi()` is a no-op when called again with the same setup.
- `mpremote exec/fs` interrupts the running app (the web server stops, the hotspot stays up). Reset the board
  afterwards (press EN, or toggle RTS over serial).
- **The simulator runs CPython, so it will not catch MicroPython-only errors.** Always run `board_check.py` on the real
  board after changing Python in `src/`.
- No `**` dict unpacking in calls or literals on MicroPython: use `dict.update()`.
- `os.listdir`, `os.stat`, `os.rmdir` exist, but there is no `shutil` / `os.walk`; delete folders manually.
- Avoid f-strings with complex expressions and `typing`; keep to simple, small syntax.
- `asyncio` is `uasyncio` there. `util.py` hides the CPython/MicroPython differences for time (`ticks_ms`,
  `ticks_diff`) and small helpers such as `clamp`; use those instead of `time.*` directly.
- Files copied to the board must not start with a UTF-8 BOM (it breaks the import). On Windows write with
  `[IO.File]::WriteAllText($p, $text, (New-Object Text.UTF8Encoding $false))`, not `Set-Content -Encoding utf8`.
- After a reset, `mpremote` may say "could not enter raw REPL": wait about 3 s and retry.
- A board without auto-reset needs BOOT held for flashing (`flash.ps1 -ManualBoot`).
- Test code that blocks (like `urllib` in the same event loop as the simulator server) will deadlock: use
  `asyncio.to_thread`.

## Tests

| Script | Covers |
|---|---|
| `dev/selftest.py` | protocol and engine: limits, slew, sweeps, groups, scenes, sequences, profiles, driver, persistence, failsafe |
| `dev/test_addons.py` | add-on scan, one-time seeding (Project Clamp v19 numbers), `/a/<id>` serving, 404, delete + redeploy (on a copy of `www`) |
| `dev/test_profiles.py` | loaded profile, modified detection, unload modes, persistence |
| `dev/test_led.py`, `dev/test_hub.py` | LED states; hub, event log, failsafe, idle, supervisor, low memory, backup, safe mode |
| `dev/test_limits.py` | v2 limits: the reported bug, each field alone on every channel, 22 invalid inputs, power loss mid-save, read-back mismatch, `.bak` restore |
| `dev/test_calib.py` | calibration: neutral start, +-1/+-5 nudges, marks (5 us back), save keeps home, cancel / E-STOP / joint off / phone leaving restore, dead-man |
| `dev/test_security.py` | setup lock, password rules, 3-phone limit, rate limit, input screening, BOOT-hold reset |
| `dev/test_pad.py` | PS4 controller (fake `ds4`): connect / lost / E-STOP, every button, speed + position mode, 5 speeds and editable times, rumble at limits, HOME glide, auto-arm, light bar incl. blinking red, even speed with Reverse, settings validation and migration |
| `dev/test_web31.py` | gzip pages, reused send buffer, concurrent page loads, live-stream pause |
| `dev/test_assign.py`, `dev/test_coupler.py`, `dev/test_rec.py` | v4.0: button assignment (a function fires only from its button, a taken button is freed, E-STOP cannot be unassigned, reset, restart), couplers (each moves only its channel between its ends), record / play (>= 3 poses replay in order within 20 % timing, 20 recordings replay their own path with RAM flat, low flash refuses and keeps the old ones, stop on E-STOP / controller lost / joint off) |
| `dev/board_check.py` | on hardware: import, add-on scan, seeding, limits on real flash, memory |

`tools\test.ps1` runs all of them except `board_check.py`. Each test uses its own port and `dev/testdata*` folder.

`selftest.py` has one timing-sensitive check ("travel time slews (mid-way)") that can fail under heavy machine load;
rerun before suspecting the code.

Not covered by any automated test: real servo motion, a real phone over the real Wi-Fi, macOS/Linux flashing.

## Conventions

- ASCII-friendly docs; Markdown, short paragraphs, tables for reference.
- Line endings: `.gitattributes` normalises text to LF in the repo, PowerShell scripts to CRLF.
- Generated files (`docs/img/*.png`) come from `make_screenshots.py`; `wiring.svg` is edited by hand.
- Logs and test data are ignored (`.gitignore`): do not commit `dev/*.log`, `dev/testdata*`, `dev/data`.
- Commit messages: short imperative subject, then a paragraph on the why.

## Environment notes for assistants

- The repository is private. Work happens on our Windows laptop (`Documents\Project-Clamp-ESP`), where `git`
  is authenticated. Cloud sandboxes have no GitHub access.
- Use the file-write tool in whole-file mode for existing files; write `.svg`/`.png` through a text extension and
  rename, because some tools treat image extensions as binary.
- Inline PowerShell via `-Command` loses `$` variables in some tool wrappers: put the script in a `.ps1` file and run
  it with `-File`.
- Board hardware notes and our own board are in [ESP-NOTES.md](ESP-NOTES.md).

## How the firmware is wired (event hub)

Nothing calls anything in a chain. A message handler (`App.m_*`) changes state, then announces it:
`self.hub.emit('ch', [3])`. Subscribers are registered once in `App.wire()`; each one reacts to a topic (`val ch ens
master set lists full clients drv prof`). `hub.py` merges bursts (id lists are unioned, `None` = everything), flushes
topics in a fixed order, and isolates failing subscribers. To add a feature that reacts to a change, add one
subscriber; to make a new kind of change visible everywhere, emit the right topic.

Background tasks (`engine_loop`, `led_loop`, per-phone senders, the BOOT button) sleep on an `asyncio.Event` and are
woken by the hub; only `house_loop` ticks, once a second (`guard.py`: save debounce, failsafe, idle, driver recovery,
Wi-Fi self-heal, memory guard, watchdog feed). Every task runs under `App.keep()`, which logs and restarts a crash.

`main.py` owns the watchdog timer and the crash counter (`/data/crash.json`); three crashes in a row start the app in
safe mode. `store.py` keeps a `.bak` of every file and falls back to it on a damaged read.
