# Developer notes

For contributors, for us coming back months later, and for anyone picking the project up later.
Read this first, then the code. Last updated for version 1.1.0.

## One-paragraph summary

An ESP32 running **MicroPython** creates a Wi-Fi access point (`192.168.4.1`), runs a hand-written **async HTTP +
WebSocket server** and a **captive-portal DNS**, and drives a **PCA9685** over I2C. A **20 ms engine loop** computes
each channel's output (slew limits, sweeps, scenes, sync groups) and writes only changed channels. The UI is **one
self-contained HTML file**. Settings live as JSON in the board's `/data`. The same Python files also run under
**CPython** on a PC (the simulator), which is how almost everything is tested without hardware.

## Repository map

```
README.md                      landing page (keep it short; details live in docs/)
CHANGELOG.md                   user-visible changes per version
requirements.txt               esptool, mpremote (what a user needs)
requirements-dev.txt           + websockets, playwright (simulator, tests, screenshots)
tools/                         Windows PowerShell scripts: install setup flash deploy repl ports sim test (+ _common.ps1)
docs/                          guides; docs/img holds screenshots (generated) and wiring.svg (hand-drawn)
16-channel-servo-tester/
  README.md                    project-level readme (short; links to ../docs)
  src/                         EXACTLY what is copied to the board
    main.py                    boot: Wi-Fi AP, OE pin, starts App (hardware glue for MicroPython)
    app.py                     App class: state, WebSocket message handlers (m_*), add-ons, persistence glue
    engine.py                  real-time model: channels, slew, sweeps, groups, counts calculation, presets
    pca9685.py                 driver for the chip (registers, prescale, all-off, sleep, reset)
    server.py                  HTTP routes, WebSocket framing, static files, /a/<id> add-on pages
    store.py                   atomic JSON persistence in /data, debounced writes
    util.py                    helpers that differ between MicroPython and CPython
    www/index.html             the whole web app (HTML + CSS + JS in one file)
    www/addons/<id>/           add-ons: addon.json + page.html
  dev/
    sim.py                     CPython host: fake I2C/PCA9685, serves the app on http://localhost:8080
    selftest.py                end-to-end test of the engine/protocol through the simulator
    test_addons.py             tests add-on seeding / serving / deleting on a copy of www
    make_screenshots.py        builds a demo setup and writes docs/img/*.png (Playwright + Chrome)
    board_check.py             runs ON the ESP via mpremote: compile check, add-on scan, free RAM/flash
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

It must end with `RESULT  : OK`. It prints MicroPython version, add-ons found, profiles, free RAM and flash.

## Runtime model

- **Engine loop** (`App.loop`, 20 ms): `engine.step()` moves each channel's current value toward its target at the
  channel's speed (`tt` = seconds for the full range), applies sweeps and group offsets, and calls `write()` only when
  a channel's counts signature changed.
- **Channels** are dicts (see `new_channel` in `engine.py`): `m` mode, `mn/mx/c` min, max, home, `v` value, `tt`
  travel time, `rv` reverse, `tr` trim, `a0/a1/sa` angle calibration, `ph` phase delay, `g/gi` sync group / inverted,
  `sw*` sweep, `en` enabled. Modes: servo (us), pwm (%), raw (counts), dig.
- **Safety rules (do not weaken):** everything is OFF after boot (`boot_state` forces `en=False`); output needs the
  master switch **and** the channel switch; values are always clamped to `mn..mx`; failsafe acts like E-STOP when
  no client is connected for `fs` seconds while any channel is on.
- **Persistence:** `store.py` writes JSON files under `/data` (`settings.json`, `channels.json`, `scenes.json`, `seqs.json`,
  `profiles.json`, `presets.json` and the add-on `seeded.json` list) atomically (write temp, rename) and debounced, because flash writes are slow. Use
  `mark(name)` then let it flush, or `save_now(name)` for things that must survive an immediate power cut.
- **Memory:** about 83 KB RAM free after boot with one add-on. Keep new code small and avoid big temporary lists;
  check free RAM with `board_check.py` after adding features.

## WebSocket protocol

One socket at `/ws` (the server accepts any path that starts with `/ws`). Messages are JSON objects. **Client to board:** `{"t": "<name>", ...}`. The board dispatches to
`App.m_<name>(client, msg)` (`getattr(self, 'm_' + t)`), so adding a message means adding a method.

Current messages (see `def m_` in `app.py` for the fields of each):

| Area | Messages |
|---|---|
| session | `hello`, `ping`, `sys` |
| channels | `set`, `setp`, `en`, `center`, `cfg`, `cfgm`, `reset_ch`, `sweep`, `esccal` |
| safety | `master`, `estop` |
| driver | `drv`, `sleep`, `swrst`, `reinit`, `scan`, `reboot`, `factory` |
| scenes | `scene_save`, `scene_load`, `scene_del`, `seq_save`, `seq_del`, `seq_play`, `seq_stop` |
| profiles / presets | `prof_save`, `prof_load`, `prof_del`, `prof_boot`, `preset_save`, `preset_apply`, `preset_del` |
| add-ons | `addon_del` |

**Board to clients** (broadcast with `bc`, or a reply to one client), by `t`: `full` (everything, sent in answer to
`hello`), `ch` / `chs` (channel config, one or all), `s` (settings), `live` (current positions, streamed while
something changes), `ens` (enable flags), `master` (output switch), `lists` (scenes, sequences, profiles, presets,
add-ons), `sys` (memory, uptime, clients), `scan` (I2C scan result), `toast` (a message to show). Driver status rides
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
| `dev/test_addons.py` | add-on scan, one-time seeding, `/a/<id>` serving, 404, delete + redeploy (on a copy of `www`) |
| `dev/board_check.py` | on hardware: compile, scan, seeding, memory |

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
