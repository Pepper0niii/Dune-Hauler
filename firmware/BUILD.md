# v3: ESP32_SERVO_TESTER_PAD (MicroPython 1.29.0 + ROMFS + Bluepad32 = PS4 controller)

`ESP32_SERVO_TESTER_PAD-v1.29.0-romfs-ps4.bin` (flashed by `tools\flash.ps1` by default from v3, at 0x1000) is the
v2 firmware below plus the PS4 controller: Bluepad32 + BTstack (Bluetooth Classic) and the C module `ds4`
(`firmware/usermod/ds4/ds4.c`, about 300 lines; its Python API is described at the top of that file).

- **Same flash layout as v2** (table below): app 1.78 MB of the 1.81 MB slot, so `/data` (settings, calibration,
  profiles) survives the upgrade. Room was made by leaving out features the app never uses: btree, ESP-NOW, Ethernet.
- **MicroPython's own Bluetooth (BLE) is off**: the radio's Bluetooth belongs to Bluepad32. Controller mode is dual
  (BTstack's ESP32 port only builds Bluetooth Classic in dual mode); Bluetooth runs on core 0, MicroPython on core 1.
- **RAM**: BTstack's incoming buffer was 20 x 1 KB (sized for audio / network); a gamepad needs 8 x 256 B
  (`btstack-servo-tester.patch`). Static RAM 67.4 KB vs 55.9 KB in v2.

Build (Linux, ESP-IDF v5.5.2, MicroPython v1.29.0 checkout):

    git clone --recursive https://github.com/ricardoquesada/bluepad32.git     # tested: 80d6314, BTstack 8a8b616
    cd bluepad32/external/btstack && git apply ../patches/*.patch && git apply <repo>/firmware/btstack-servo-tester.patch
    cd <micropython>/ports/esp32 && source <esp-idf>/export.sh
    export BLUEPAD32_ROOT=<path to bluepad32>
    make BOARD_DIR=<repo>/firmware/board/ESP32_SERVO_TESTER_PAD BUILD=build-PAD \
         USER_C_MODULES=<repo>/firmware/usermod/micropython.cmake
    python -m esptool --chip esp32 merge_bin --target-offset 0x1000 -o ESP32_SERVO_TESTER_PAD-v1.29.0-romfs-ps4.bin \
         --flash_mode dio --flash_size 4MB 0x1000 build-PAD/bootloader/bootloader.bin \
         0x8000 build-PAD/partition_table/partition-table.bin 0x10000 build-PAD/micropython.bin

v3.1 also patches MicroPython itself (`micropython-servo-tester.patch`, `git apply` in the MicroPython checkout):
`ports/esp32/gccollect.c` lets the Python heap grow only while `MICROPY_GC_NET_RESERVE` (16 KB, set in the board's
`mpconfigboard.h`) stays free for Wi-Fi and Bluetooth. Without it one heap growth could take all the network memory.
The start heap (80 KB) and the reserve can be changed without reflashing: NVS namespace `servotester`, keys `heapkb`
(48-160) and `netreskb` (0-64); `btstackkb` (4-12, default 8) sets the Bluetooth task stack (`usermod/ds4/ds4.c`).
`ports/esp32/main.c` falls back to the built-in size if the tuned heap cannot be allocated.
`ports/esp32/network_wlan.c` pins the hotspot to WPA2-AES (CCMP) with group re-keying off: with the IDF defaults
clients lost ~8 s of traffic about every 60 s.

The BTstack patch also guards one `idf_build_set_property` call in BTstack's `BTstack_project.cmake` (MicroPython's build
reads component files before that command exists).

# Project firmware: ESP32_SERVO_TESTER (MicroPython 1.29.0 + ROMFS)

`ESP32_SERVO_TESTER-v1.29.0-romfs.bin` is stock MicroPython v1.29.0 for a generic ESP32 with one change: **ROMFS** is
switched on, and the partition table has a 128 KB `romfs` partition. `tools\deploy.ps1` compiles the app's modules to
`.mpy` and writes them into that partition (`mpremote romfs deploy`); MicroPython then runs them **from flash in place**
instead of copying them into RAM.

Why: the app's code took about 70 KB of the ~115 KB Python heap. Measured on the team's board with
`dev/board_soak.py` (3 phones + page loads, 3 minutes): with the stock firmware the network memory fell to a few hundred
bytes and page loads failed; with this firmware see docs/DEVELOPER.md ("Memory") for the numbers.

You do **not** need to rebuild this file to change the app: Python changes are deployed with `tools\deploy.ps1`.
Rebuild it only to change the firmware itself (e.g. a newer MicroPython).

## Flash layout (same data area as stock, so /data survives a firmware update)

| Partition | Offset | Size |
|---|---|---|
| bootloader | 0x1000 | |
| partition table | 0x8000 | |
| nvs | 0x9000 | 24 KB |
| phy_init | 0xF000 | 4 KB |
| factory (MicroPython) | 0x10000 | 1856 KB |
| romfs (app code) | 0x1E0000 | 128 KB |
| vfs (/data, /www, main.py) | 0x200000 | rest of flash (created by MicroPython) |

Update an existing board and keep its settings: `tools\flash.ps1 -SkipErase` (add `-ManualBoot` on boards without
auto-reset: hold BOOT, tap EN, release BOOT), then `tools\deploy.ps1`.

## How it was built (Linux; about 20 minutes)

```bash
git clone -b v5.5.2 --depth 1 --recursive --shallow-submodules https://github.com/espressif/esp-idf
cd esp-idf && ./install.sh esp32 && cd ..
git clone -b v1.29.0 --depth 1 https://github.com/micropython/micropython mp
make -C mp/mpy-cross
source esp-idf/export.sh
cd mp/ports/esp32
make submodules BOARD_DIR=<repo>/firmware/board/ESP32_SERVO_TESTER
make BOARD_DIR=<repo>/firmware/board/ESP32_SERVO_TESTER
# result: build-ESP32_SERVO_TESTER/firmware.bin  ->  copy to firmware/ESP32_SERVO_TESTER-v1.29.0-romfs.bin
```

The board folder `board/ESP32_SERVO_TESTER` is `boards/ESP32_GENERIC` plus `#define MICROPY_VFS_ROM (1)` and
`sdkconfig.romfs` (selects the port's own `partitions-4MiB-romfs.csv`), plus
`MICROPY_GC_INITIAL_HEAP_SIZE (80 * 1024)`: the app needs ~45 KB of Python heap; with the stock 56 KB the heap always
had to grow, and every growth step doubles it with memory taken from Wi-Fi. Built 2026-11-11, ESP-IDF v5.5.2.
