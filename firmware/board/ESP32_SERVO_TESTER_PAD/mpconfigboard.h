#ifndef MICROPY_HW_BOARD_NAME
#define MICROPY_HW_BOARD_NAME "ESP32 (16 Channel Servo Tester v3, ROMFS, PS4)"
#endif
#ifndef MICROPY_HW_MCU_NAME
#define MICROPY_HW_MCU_NAME "ESP32"
#endif

// The app's compiled modules run from the "romfs" flash partition (see v2 notes in firmware/BUILD.md).
#define MICROPY_VFS_ROM (1)
// v3.1: Python heap at start (100 KB was measured to cost the network exactly those 20 KB: back to 80) ...
#define MICROPY_GC_INITIAL_HEAP_SIZE (80 * 1024)
// ... and when it grows, at least this much always stays free for Wi-Fi, lwIP and Bluetooth (gccollect.c patch).
// Both can be changed WITHOUT reflashing: NVS namespace "servotester", keys heapkb / netreskb (see gccollect.c).
#define MICROPY_GC_NET_RESERVE (16 * 1024)
// No MicroPython BLE: Bluetooth is used by Bluepad32 (PS4 controller, module 'ds4').
#define MICROPY_PY_BLUETOOTH (0)
// Not used by the Servo Tester; left out to make room for Bluetooth Classic (same flash layout as v2).
#define MICROPY_PY_ESPNOW (0)
#define MICROPY_PY_NETWORK_LAN (0)
