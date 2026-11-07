# Project Clamp: the guide

Everything in this repository is organised as **one branch per project**. This page (`main`) holds no project files: it is
the map. Pick a branch below, open it, and start with its README.

> Repository: <https://github.com/Pepper0niii/Dune-Hauler> (private; your colleague needs to be added as a collaborator).

## The projects (branches)

| Branch | What it is | Status | Open it |
|---|---|---|---|
| **`AI-Robot`** | A voice-controlled fetch robot ("Max"): RC truck (Traxxas Maxx 4S) + NVIDIA Jetson Orin Nano Super + Raspberry Pi Pico safety board + camera, mic, speaker and a clamp. Runs fully offline. Software, Pico firmware, tests and a build guide with a Qatar shopping list. | **Study: not built or tried yet.** Written and checked in a simulator only. Nothing has run on the real Jetson, Pico or truck. | [Browse](https://github.com/Pepper0niii/Dune-Hauler/tree/AI-Robot) · [Guide](https://github.com/Pepper0niii/Dune-Hauler/blob/AI-Robot/docs/KIT.md) |
| **`Clamp-Arm`** | The 3D-printed arm with a crab-claw gripper for 200 ml and 330 ml bottles: parametric Python CAD, resin print kits (Phrozen TR300), RDS3225 servos, 3D viewers, Arduino firmware. Versions v1 to v18. | **v18 is current.** v17 is the last version reported as printed and tested. | [Browse](https://github.com/Pepper0niii/Dune-Hauler/tree/Clamp-Arm) · [Version index](https://github.com/Pepper0niii/Dune-Hauler/blob/Clamp-Arm/INDEX.md) · [Print kit](https://github.com/Pepper0niii/Dune-Hauler/tree/Clamp-Arm/print_kit) |
| **`ESP-Web-Apps`** | ESP32 servo tester: the ESP32 makes its own Wi-Fi hotspot and serves a phone web app that drives a 16-channel PCA9685 board (servos, ESCs, LEDs). Has an add-on with a live emulator of the clamp arm. | v1.1.0. Runs on a real ESP32 + PCA9685. Servo motion under real load **not** tested yet. | [Browse](https://github.com/Pepper0niii/Dune-Hauler/tree/ESP-Web-Apps) · [Getting started](https://github.com/Pepper0niii/Dune-Hauler/blob/ESP-Web-Apps/docs/GETTING-STARTED.md) |

### How they fit together

```
   AI-Robot  ── the robot: truck + Jetson + Pico; it carries a clamp
      │
      │ clamp / lift servos
      ▼
   Clamp-Arm ── the printed arm that is meant to be that clamp
      ▲
      │ bench test: move and calibrate the arm's servos from a phone
   ESP-Web-Apps ── ESP32 + PCA9685 tester with a Clamp-Arm emulator add-on
```

Known gap: the robot's config has a generic `clamp` (open/close pulses) and an optional `lift` servo. It does not yet
use the arm's v18 geometry, limits or firmware. Connecting them is open work.

## Get a branch

Each project is its own branch, so you only download what you need. **`Clamp-Arm` is large (about 1 GB of generated CAD
output); the other two are small.**

```bash
git clone --branch AI-Robot --single-branch https://github.com/Pepper0niii/Dune-Hauler.git AI-Robot
git clone --branch ESP-Web-Apps --single-branch https://github.com/Pepper0niii/Dune-Hauler.git ESP-Web-Apps
git clone --branch Clamp-Arm --single-branch --depth 1 https://github.com/Pepper0niii/Dune-Hauler.git Clamp-Arm   # big
```

Or, in a clone you already have: `git fetch origin && git switch AI-Robot`.

## Open work

1. First real bring-up of the AI Robot on the Jetson and truck (`docs/BRINGUP_PROMPT.md` on that branch). Until then it
   stays "study".
2. Print and test the v18 clamp arm.
3. Connect the arm to the robot (clamp/lift limits and geometry).
4. Test servo motion under load with the ESP32 tester.

## Older branches (kept, but do not use)

These were created by automatic the team session names and are superseded. They are not deleted; see
[`docs/BRANCHES.md`](docs/BRANCHES.md) for exactly what replaces each one and when they are safe to delete.

| Old branch | Use instead |
|---|---|
| `max-robot-kit` | `AI-Robot` |
| an earlier work branch | `AI-Robot` (it was an identical copy) |
| an earlier work branch | `Clamp-Arm` |
| an earlier work branch | `Clamp-Arm` (includes its A4 schematic pack) |

## Working in parallel (you, your colleague, your colleague's the team)

See [`CONTRIBUTING.md`](CONTRIBUTING.md) for branch naming and the workflow, and [the project notes](the project notes) for the rules
every the team session should follow.
