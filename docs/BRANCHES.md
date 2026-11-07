# Branches: what each one is, and what replaced the old ones

## Current branches

| Branch | Content | Based on |
|---|---|---|
| `main` | This guide only (README, the project notes, CONTRIBUTING.md, this page) | placeholder README |
| `AI-Robot` | The voice-controlled fetch robot ("Max") | `max-robot-kit` (`8262f66`) + one commit: status banner, name, clone command |
| `Clamp-Arm` | The clamp arm, v18 | an earlier work branch (`6aed307`) merged with an earlier work branch (`9043f81`), plus `INDEX.md` and the project notes |
| `ESP-Web-Apps` | ESP32 servo tester | unchanged (`bd50f9a`) |

The new branches **contain** the old commits as ancestors, so nothing is lost and `git log` still shows the whole history.

## Old branches

| Old branch | Tip | Replaced by | Notes |
|---|---|---|---|
| `max-robot-kit` | `8262f66` | `AI-Robot` | |
| an earlier work branch | `8262f66` | `AI-Robot` | Same commit as `max-robot-kit` |
| an earlier work branch | `6aed307` | `Clamp-Arm` | v18 |
| an earlier work branch | `9043f81` | `Clamp-Arm` | Older (v17 era) plus the v16 Design B A4 pack, which `Clamp-Arm` includes. Its two files `jaw_left_spline.stl`/`spline_test.stl` belong to a v17 option that v18 dropped on purpose, so they are not in `Clamp-Arm`; they stay reachable in this old branch's history. |

## Cleaning up (only you can decide this)

When you are happy with the new branches, the four old branches can be deleted on GitHub (Branches page → bin icon).
Every commit on them is already contained in a new branch, so the history is not lost. Check first:
`git branch -r --contains <old-tip>` should list the new branch.

The branch an earlier work branch was a first attempt that put all projects into folders on one branch. It is
superseded by this layout and can be deleted too.
