// Both of these can be set by mpconfigboard.cmake if a BOARD_VARIANT is
// specified.

#ifndef MICROPY_HW_BOARD_NAME
#define MICROPY_HW_BOARD_NAME "ESP32 (16 Channel Servo Tester, ROMFS)"
#endif

#ifndef MICROPY_HW_MCU_NAME
#define MICROPY_HW_MCU_NAME "ESP32"
#endif

// 16 Channel Servo Tester: ROMFS on. The app's compiled .mpy modules live in the "romfs" flash partition and run from
// flash in place, instead of being loaded into RAM (that used ~70 KB of the ~115 KB Python heap).
#define MICROPY_VFS_ROM (1)

// Start the Python heap at 80 KB instead of 56 KB. The app needs ~45 KB live (measured); with 56 KB the heap always
// had to grow, and each growth step DOUBLES it (+56 KB) by taking memory away from Wi-Fi and the sockets. 80 KB leaves
// ~35 KB headroom for phone traffic, so it normally never grows, and Wi-Fi keeps ~35 KB more.
#define MICROPY_GC_INITIAL_HEAP_SIZE (80 * 1024)
