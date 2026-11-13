# Project Clamp: the guide

Everything in this repository is organised as **one branch per project**. This page (`main`) holds no project files: it is
the map. Pick a branch below, open it, and start with its README.

> Repository: <https://github.com/Pepper0niii/Dune-Hauler> (private; your colleague needs to be added as a collaborator).

## The projects (branches)

| Branch | What it is | Status | Open it |
|---|---|---|---|
| **`AI-Robot`** | A voice-controlled fetch robot ("Max"): RC truck (Traxxas Maxx 4S) + NVIDIA Jetson Orin Nano Super + Raspberry Pi Pico safety board + camera, mic, speaker and a clamp. Runs fully offline. Software, Pico firmware, tests and a build guide with a Qatar shopping list. | **Study: not built or tried yet.** Written and checked in a simulator only. Nothing has run on the real Jetson, Pico or truck. | [Browse](https://github.com/Pepper0niii/Dune-Hauler/tree/AI-Robot) · [Guide](https://github.com/Pepper0niii/Dune-Hauler/blob/AI-Robot/docs/KIT.md) |
| **`Clamp-Arm`** | The 3D-printed arm with a crab-claw gripper for 200 ml and 330 ml bottles: parametric Python CAD, resin print kits (Phrozen TR300), RDS3225 servos, 3D viewers, Arduino firmware. Versions v1 to v19.1. | **v19.1 is current**: v19 (a printed housing round every servo, claws on one rigid frame with M3 stop pins, hard-coded firmware limits) made stiffer: rounded, deeper arm links, stiffer boxed crab claws (a flatter pocket instead of the square V, 18 mm flat fingertips for boxes and small things), 16 mm claw gears. Every part checked to fit together. **Not printed or tested yet.** v18 is the last version reported as printed and tested. | [Browse](https://github.com/Pepper0niii/Dune-Hauler/tree/Clamp-Arm) · [Version index](https://github.com/Pepper0niii/Dune-Hauler/blob/Clamp-Arm/INDEX.md) · [Print kit](https://github.com/Pepper0niii/Dune-Hauler/tree/Clamp-Arm/print_kit) · [Design B, no swivel](https://github.com/Pepper0niii/Dune-Hauler/tree/Clamp-Arm/print_kit/no_swivel) · [v19.1 write-up and checks](https://github.com/Pepper0niii/Dune-Hauler/blob/Clamp-Arm/README.md) · [firmware (v19.1)](https://github.com/Pepper0niii/Dune-Hauler/tree/Clamp-Arm/firmware/clamp_arm_v19_1) · v19.1 3D viewer · v19.1 assembly guide · [FDM handover prompt](https://github.com/Pepper0niii/Dune-Hauler/blob/Clamp-Arm/docs/fdm_handover_prompt.md) |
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
use the arm's v19.1 geometry, limits or firmware. Connecting them is open work.

## What things are called

One robot or part sometimes has several names in the files. This is the translation.

| You will see | It means |
|---|---|
| **Project-Clamp** | This repository (the name stays) |
| **AI Robot**, **Max**, **fetchbot** | The same thing: the `AI-Robot` branch. "Max" is its spoken name and wake word; `fetchbot` is the name of its background service in the code |
| **Clamp**, **clamp arm**, **v19.1** | The printed arm and gripper on the `Clamp-Arm` branch; `vN` is the design version (v1 oldest, v19.1 newest; v18.1 is the 52 mm refit between v18 and v19, v19.1 is v19 made stiffer) |
| **`out_vN/`** (in `Clamp-Arm`) | Everything the CAD script of version N produced (3D files, viewer data, a report). Not a release folder |
| **`print_kit/`** | The print-ready files for the current version |
| **ESP32 servo tester**, **16 Channel Servo Tester** | The `ESP-Web-Apps` branch (the app's own name is "16 Channel Servo Tester") |
| **Jetson** | The NVIDIA Jetson Orin Nano Super, the robot's brain computer |
| **Pico** | The Raspberry Pi Pico 2 board that keeps the truck safe on its own |
| **PCA9685** | A 16-channel servo driver board (used by the servo tester and optionally the robot) |
| **RDS3225** | The servo the arm is designed around (25 kg·cm) |
| **TR300** | The Phrozen TR300 resin 3D printer the arm is designed for |
| **Voltaat**, **SmartQat** | Online shops in Doha for the arm's screws and bearings |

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
2. Print and test the v19.1 clamp arm (Design B, no swivel, first).
3. Connect the arm to the robot (clamp/lift limits and geometry).
4. Test servo motion under load with the ESP32 tester.

## Renamed branches

These branches had automatic or unclear names and were replaced (their commits live on inside the new branches, so
nothing was lost). Details in [`docs/BRANCHES.md`](docs/BRANCHES.md).

| Old name (deleted) | Now |
|---|---|
| `max-robot-kit`, an earlier work branch | `AI-Robot` |
| an earlier work branch, an earlier work branch | `Clamp-Arm` |
| an earlier work branch | (a temporary working branch, removed) |

## Working in parallel (you, your colleague, your colleague's the team)

See [`CONTRIBUTING.md`](CONTRIBUTING.md) for branch naming and the workflow, and [the project notes](the project notes) for the rules
every the team session should follow.
