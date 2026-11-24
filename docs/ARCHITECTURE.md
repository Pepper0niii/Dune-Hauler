# Architecture

How the 16 Channel Servo Tester (4.0.0) works, in diagrams. The words behind them are in the
[developer notes](DEVELOPER.md); file sizes and roles in the [code map](STATS.md#code-map).

## 1. The system

```mermaid
flowchart LR
    subgraph Users
        P1["Phone 1"]
        P2["Phone 2"]
        C["PS4 DualShock 4"]
    end
    subgraph ESP32["ESP32-WROOM-32"]
        AP["Wi-Fi hotspot<br/>WPA2-AES, 192.168.4.1"]
        BT["Bluetooth Classic<br/>(Bluepad32 in the firmware)"]
        APP["MicroPython app<br/>(runs from flash, ROMFS)"]
        NVS[("/data<br/>settings, channels,<br/>profiles, pad")]
    end
    P1 & P2 -- "HTTP + WebSocket" --> AP --> APP
    C -- "reports 50/s" --> BT --> APP
    APP -- "rumble, light bar" --> BT
    APP <--> NVS
    APP -- "I2C" --> PCA["PCA9685"] --> SERVO["16 servo outputs"]
    PSU["Servo supply 6 V"] --> PCA
```

## 2. The code (`16-channel-servo-tester/src/`)

The `App` class is assembled from small mixins, so no file grows past what MicroPython can load comfortably.

```mermaid
flowchart TB
    main["main.py<br/>2 lines"] --> start["start.py<br/>Wi-Fi first, watchdog,<br/>crash counter, safe mode"]
    start --> app
    subgraph app["App (app.py) = mixins"]
        direction LR
        chmsg["chmsg.py<br/>channels, scenes,<br/>presets"]
        calib["calib.py<br/>calibration,<br/>Set HOME"]
        prof["profiles.py<br/>profiles, boot"]
        pad["pad.py<br/>PS4 controller"]
        padmap["padmap.py<br/>button map,<br/>couplers"]
        rec["rec.py<br/>record, play"]
        sec["sec.py<br/>password, rate limit,<br/>phone limit"]
        guard["guard.py<br/>memory guard,<br/>failsafe, idle"]
        led["led.py<br/>status LED"]
    end
    app --> engine["engine.py<br/>channels, Reverse,<br/>move_by, 20 ms loop"]
    engine --> limits["limits.py<br/>THE limits rule"]
    engine --> pca["pca9685.py"]
    app --> server["server.py<br/>HTTP, WebSocket,<br/>captive DNS, gzip"]
    app --> hub["hub.py<br/>event hub"]
    app --> store["store.py<br/>safe saves"]
    pad -. "C module" .-> ds4["ds4 (firmware)<br/>Bluepad32"]
    pad --> padmap
    pad --> rec
    rec --> store
```

`padmap.py` and `rec.py` (4.0) are mixins like the others; `pad.py` calls them from `pad_step`.

## 3. A tap on the phone, all the way to the servo

```mermaid
sequenceDiagram
    autonumber
    participant Ph as Phone page
    participant S as server.py
    participant A as App (m_set)
    participant E as engine.py
    participant H as hub.py
    participant D as PCA9685
    Ph->>S: WebSocket {"t":"set","i":1,"v":1600}
    S->>A: screen() checks the frame, allow() rate limit
    A->>E: set_value(1, 1600) - clipped to min..max
    A->>H: emit('val')
    H-->>E: wake engine_loop
    E->>D: write(1) - only channels whose output changed
    H-->>Ph: "live" positions (small, merged)
```

Every way of moving a joint - phone, Clamp page, controller, scene, calibration - ends in the same
`engine.set_value()`, so the limits apply to all of them.

## 4. The PS4 controller path

```mermaid
sequenceDiagram
    participant DS as DualShock 4
    participant BT as ds4 C module (BT task)
    participant P as pad.py (pad_loop, 50/s)
    participant E as engine.py
    DS->>BT: HID report (sticks, buttons)
    Note over BT: keeps only the LATEST report
    P->>BT: ds4.read()
    P->>P: dead zone, speed level time
    P->>P: buttons -> functions (button map, padmap.py), couplers, Record / Play (rec.py)
    P->>E: move_by() then set_value() (limits apply)
    P-->>BT: ds4.rumble() at a limit, ds4.color() for the light bar
    Note over P: no new report for 1 s = controller lost = all outputs OFF
```

### 4b. Choosing buttons, couplers, recording (4.0)

```mermaid
flowchart LR
    B["15 buttons<br/>one bit mask"] --> M["button map<br/>pad.json 'bm'<br/>(default = today's pad)"]
    M --> F{"function"}
    F --> OLD["E-STOP, joints, HOME,<br/>mode, speed, grip step"]
    F --> CP["coupler: its channel<br/>to the other end<br/>(min or max)"]
    F --> RC["Record"]
    F --> PL["Play N"]
    CP --> E["engine.set_value<br/>(limits apply)"]
    PL --> E
```

```mermaid
stateDiagram-v2
    [*] --> idle
    idle --> rec: Record (joints on, flash free)
    rec --> idle: Record again = saved as Rec N
    rec --> idle: cap 400 points / 5 min = saved, long rumble
    rec --> idle: E-STOP, controller lost, joint off = dropped
    idle --> ease: Play N (file loaded into RAM)
    ease --> play: arm reached the first pose (HOME speed)
    play --> idle: end of the recording
    ease --> idle: any Play button, E-STOP, controller lost, joint off
    play --> idle: any Play button, E-STOP, controller lost, joint off
```

Only the recording being made or played is in RAM (two `array('i')`); each recording is its own file `rec<N>.json`.

## 5. Safety states of the joints

```mermaid
stateDiagram-v2
    [*] --> Off: power-up (everything OFF)
    Off --> Armed: phone switches ON<br/>or SHARE 1 s<br/>or first controller connect after power-up
    Armed --> Off: switch OFF / SHARE 1 s
    Armed --> Stopped: E-STOP (page, PS, BOOT)<br/>controller lost<br/>failsafe, idle
    Stopped --> Armed: SHARE 1 s or phone ON
    Armed --> Calibrating: Calibrate
    Calibrating --> Armed: Save / Cancel
    Calibrating --> Stopped: E-STOP, phone left
```

## 6. Light bar colour (`pad.py`, `pad_color`)

Checked top to bottom; the first match wins.

```mermaid
flowchart TD
    A{"Driver board missing<br/>or safe mode?"} -- yes --> R["blinking RED"]
    A -- no --> B{"E-STOP?"} -- yes --> W["white"]
    B -- no --> C{"Calibrating?"} -- yes --> PU["purple"]
    C -- no --> D{"Joints off?"} -- yes --> DW["dim white"]
    D -- no --> L["speed level:<br/>blue, cyan, green, yellow, red"]
```

## 7. Start-up

```mermaid
flowchart LR
    B["power on"] --> F["firmware: heap 80 KB,<br/>16 KB kept for Wi-Fi / BT"]
    F --> M["main.py -> start.py"]
    M --> W["Wi-Fi hotspot FIRST<br/>(gets its memory while free)"]
    W --> X{"3 crashes<br/>in a row?"}
    X -- yes --> SM["safe mode:<br/>outputs off, no boot profile"]
    X -- no --> L["load App, apply boot profile<br/>(joints come up OFF)"]
    L --> T["tasks: engine, server, LED,<br/>house (1 s), controller"]
    T --> C["controller connects -> joints ON<br/>(setting, first time only)"]
```

## 8. Saving to flash (`store.py`)

```mermaid
flowchart LR
    C["change"] --> D["debounce<br/>(or save_now)"] --> T["write name.tmp"] --> R["read back,<br/>compare"]
    R -- same --> K["keep old as .bak,<br/>rename .tmp"]
    R -- different --> X["roll back the change,<br/>report the error"]
    K --> OK["saved"]
    BOOT["start-up: file damaged?"] --> BAK["restore from .bak"]
```

Recordings use the same `store.save` (they are not rewritten by anything else; no `.bak` is kept for a recording after a
rename). The free flash is checked before a recording starts and again before it is saved.

## 9. Reverse and even speed (`engine.flip`, `engine.move_by`)

Reverse mirrors a joint around its **home**, each side scaled so min..home..max maps onto max..home..min. When home
is not in the middle (Lift: 1250 / **1777** / 1951), one step on the short side is less real travel - the joint used to
slow down near that end. Since 3.3, `move_by()` steps in **real** microseconds, so the speed is the same everywhere:

```mermaid
flowchart LR
    V["value + step"] --> Q{"Reverse on and<br/>'same speed' setting?"}
    Q -- no --> N["value + step"]
    Q -- yes --> P["real pulse = flip(value)"] --> S["real pulse - step"] --> B["back to a value = flip(...)"]
```

## 10. Memory (measured on the board)

![Network memory](img/stats-memory.svg)

The ESP32 has one pool for Wi-Fi + Bluetooth and the Python heap. The project firmware starts the heap at 80 KB and
lets it grow only while 16 KB stay free for the radio; the memory guard pauses the live stream before a phone has to
be dropped. Simple features are kept small on purpose: the five controller speed times cost 20 bytes in `pad.json`.
