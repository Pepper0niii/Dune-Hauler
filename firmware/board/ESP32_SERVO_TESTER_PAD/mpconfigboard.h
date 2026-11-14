#ifndef MICROPY_HW_BOARD_NAME
#define MICROPY_HW_BOARD_NAME "ESP32 (16 Channel Servo Tester v3, ROMFS, PS4)"
#endif
#ifndef MICROPY_HW_MCU_NAME
#define MICROPY_HW_MCU_NAME "ESP32"
#endif

// The app's compiled modules run from the "romfs" flash partition (see v2 notes in firmware/BUILD.md).
#define MICROPY_VFS_ROM (1)
// v3.1: the Python heap starts at 100 KB - what it grew to anyway with a phone connected (measured: 60-66 KB live
// + garbage between collections) - so it rarely has to grow while Wi-Fi is busy ...
#define MICROPY_GC_INITIAL_HEAP_SIZE (100 * 1024)
// ... and when it does, at least 24 KB always stay free for Wi-Fi, lwIP and Bluetooth (ports/esp32/gccollect.c patch).
#define MICROPY_GC_NET_RESERVE (24 * 1024)
// No MicroPython BLE: Bluetooth is used by Bluepad32 (PS4 controller, module 'ds4').
#define MICROPY_PY_BLUETOOTH (0)
// Not used by the Servo Tester; left out to make room for Bluetooth Classic (same flash layout as v2).
#define MICROPY_PY_ESPNOW (0)
#define MICROPY_PY_NETWORK_LAN (0)
