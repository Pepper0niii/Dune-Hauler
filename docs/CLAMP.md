# Project Clamp v19 add-on

A control page for the **Project Clamp v19** arm, **Design B**: a lift servo and a grip servo with the **crab
(toothed) claws**. Open it from the banner on the Channels tab, or `http://192.168.4.1/a/clamp`. Everything on the page
acts on the real board. With the PS4 controller you can drive the same arm without a phone: [CONTROLLER.md](CONTROLLER.md).

<p align="center">
  <img src="img/clamp-phone.png" width="24%" alt="Clamp page on a phone">
  <img src="img/clamp-phone-controls.png" width="24%" alt="Clamp page buttons">
  <img src="img/calibrate.png" width="24%" alt="Calibration with Set HOME">
</p>

## Wiring

| Board channel | Joint | Servo | Controller |
|---|---|---|---|
| CH1 | not used (the swivel of Design A) | - | - |
| CH2 | Lift (arm) | RDS3225, 270 deg | left stick |
| CH3 | Grip (crab claws) | RDS3225, 270 deg | L2 / R2, D-pad &larr; &rarr; |
| CH4 - CH7 | Right / left / front / back **coupler** (4.0, optional; channels can be changed) | servo | Circle / Square / Triangle / L3 |

Record, Play and the other pad functions of 4.0: [CONTROLLER.md](CONTROLLER.md#recording-and-playing-40). The v19 numbers
below did not change.

## The profile "Project Clamp v19" - current calibration

Calibrated on the real arm by the team (state of the board on 2026-11-16, kept through every update since). Both
servos are mounted so that they turn the other way, so both have **Reverse** on.

| Joint | Factory limits | Min | Home | Max | Notes |
|---|---|---|---|---|---|
| Lift (CH2) | 1245 - 1956 &micro;s | **1250** | **1777** | **1951** | reversed; home is near the max end |
| Grip (CH3) | 735 - 2256 &micro;s | **1241** | **1773** | **1835** | reversed; factory limits widened with *Unlock* |

```mermaid
flowchart LR
    subgraph Lift["Lift CH2 (us)"]
        direction LR
        L1["1245<br/>factory"] --- L2["1250<br/>min"] --- L3["1777<br/>HOME"] --- L4["1951<br/>max"] --- L5["1956<br/>factory"]
    end
    subgraph Grip["Grip CH3 (us)"]
        direction LR
        G1["735<br/>factory"] --- G2["1241<br/>min"] --- G3["1773<br/>HOME"] --- G4["1835<br/>max"] --- G5["2256<br/>factory"]
    end
```

Because both homes sit close to the max end, the joints used to move slower on that short side; since 3.3 they keep
the same real speed on both sides of home (Driver tab > Movement).

The add-on's built-in copy of the profile has the same numbers. It is installed only once (the first time a board
starts with the add-on) and never overwrites a profile already on the board, so updating the app keeps your own
calibration.

### How the numbers evolved

| When | Lift min / home / max | Grip min / home / max | How |
|---|---|---|---|
| 2.0.0 (design) | 1300 / 1500 / 1700 | 1402 / 1500 / 1625 | from the CAD: safe under both turning directions |
| 3.0.0 (2026-11-15) | 1305 / 1500 / 1915 | 1002 / 1500 / 1872 | first guided calibration on the arm, Reverse on |
| 2026-11-16 (before 3.3.0) | 1250 / 1777 / 1951 | 1241 / 1773 / 1835 | recalibrated by the team, new homes |

## Calibrating again

Whenever the arm changes, open **Calibrate** for the joint (`/cal?i=1` lift, `/cal?i=2` grip):

1. **Start**: the joint moves slowly to its home.
2. Nudge with **+1 / +5 &micro;s** to the end, tap **This is the MAX** (saved 5 &micro;s back); the same with
   **-1 / -5** for the MIN.
3. Optional: move the joint to where it should rest and tap **Set HOME here**. To change only the home, tap
   **Save the new HOME** (min and max are kept).
4. **Save**. The channel **and the loaded profile** are updated, so a reboot keeps it. **Cancel** puts everything back.

Wrong direction (DOWN on UP)? Tap **Reverse direction** during the calibration: the joint does not move, the buttons
swap. Need to go past the factory limits? **Unlock factory limits** (double confirmation). Full walk-through:
[User guide](USER-GUIDE.md#calibrate-a-joint).

## The page

- **Live view:** a side drawing of the arm at the position the board is **commanding** (no sensors).
- **Lift UP / DOWN, Grip OPEN / CLOSE:** press-and-hold. While your finger is down the page sends one **Step**
  (1 / 2 / 5 / 10 / 20 / 50 &micro;s, remembered per phone) every 120 ms; let go and it stops where the arm is. If the
  phone or Wi-Fi drops, the steps stop and the arm stops within one step.
- **HOME:** both joints go to home. **ON/OFF per joint**, **OUTPUT** in the header, **E-STOP** bar always visible.
- **Calibrate:** opens the guided calibration for that joint. A link at the top opens the controller page.

## Safety behaviour

- The move buttons are disabled, with the reason shown, when: not connected, the PCA9685 is missing, OUTPUT is off,
  or that joint is off.
- A move in progress ends at once on E-STOP, joint off, OUTPUT off, or a dropped connection.
- The board clips every pulse to the joint's min..max (trim included); everything powers up off.

## Older profile

Boards that ran v1.x may still have "Project Clamp v18". This page does not use it; delete it on the Profiles tab if
you do not need it.
