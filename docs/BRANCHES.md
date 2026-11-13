# Branches: what each one is, and what replaced the old ones

## Current branches

| Branch | Content | Based on |
|---|---|---|
| `main` | This guide only (README, the project notes, CONTRIBUTING.md, this page) | placeholder README |
| `AI-Robot` | The voice-controlled fetch robot ("Max") | `max-robot-kit` (`8262f66`) + one commit: status banner, name, clone command |
| `Clamp-Arm` | The clamp arm, **v19.1** (current) | an earlier work branch (`6aed307`) merged with an earlier work branch (`9043f81`), plus `INDEX.md` and the project notes; then v18.1 (`78b4d25`), v19 (`83f4184`) the completed v19 (`21f3b51`: assembly fixes, 3D viewer and guide) and v19.1 (`d738ad4`: stiffer links, claws and gears; `a633583`: flatter claw pocket and 18 mm flat fingertips) added on top |
| `ESP-Web-Apps` | ESP32 servo tester | unchanged (`bd50f9a`) |

The new branches **contain** the old commits as ancestors, so nothing is lost and `git log` still shows the whole history.

## Renamed and removed branches

The branches below were deleted after checking that every one of their commits is contained in a new branch
(`git merge-base --is-ancestor <old tip> <new branch>` succeeded for each).

| Old branch | Last commit | Now | Notes |
|---|---|---|---|
| `max-robot-kit` | `8262f66` | `AI-Robot` | |
| an earlier work branch | `8262f66` | `AI-Robot` | Same commit as `max-robot-kit` |
| an earlier work branch | `6aed307` | `Clamp-Arm` | v18 |
| an earlier work branch | `9043f81` | `Clamp-Arm` | Older (v17 era) plus the v16 Design B A4 pack, which `Clamp-Arm` includes. Two files from a v17 option that v18 dropped on purpose (`jaw_left_spline.stl`, `spline_test.stl`) are not in `Clamp-Arm`, but they remain in the history: `git show 9043f81:print_kit/with_swivel/tough_resin/spline_test.stl`. |
| an earlier work branch | | | A temporary branch for a first reorganisation attempt (everything in folders). Superseded. |

## Work branches still on GitHub

Not deleted (branch deletion is our call). Each is fully contained in `Clamp-Arm`.

| Branch | Last commit | Content |
|---|---|---|
| an earlier work branch | `922465c` | The v18.1 work (52.0 mm refit), the v19 check and completion, and v19.1. The same commit as `Clamp-Arm`. |
| an earlier work branch | `83f4184` | The first v19 work. `Clamp-Arm` is past it. |

To read an old commit, use its hash: `git show 6aed307`. It is reachable from `Clamp-Arm`.
