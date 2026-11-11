# Project firmware: ESP32_SERVO_TESTER (MicroPython 1.29.0 + ROMFS)

`ESP32_SERVO_TESTER-v1.29.0-romfs.bin` is stock MicroPython v1.29.0 for a generic ESP32 with one change: **ROMFS** is
switched on, and the partition table has a 128 KB `romfs` partition. `tools\deploy.ps1` compiles the app's modules to
`.mpy` and writes them into that partition (`mpremote romfs deploy`); MicroPython then runs them **from flash in place**
instead of copying them into RAM.

Why: the app's code took about 70 KB of the ~115 KB Python heap. Measured on our board with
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
