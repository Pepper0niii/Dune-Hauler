# 16 Channel Servo Tester v3: MicroPython ESP32 + ROMFS + PS4 controller (Bluepad32 over Bluetooth Classic).
# MicroPython's own Bluetooth (BLE / NimBLE) is OFF: the radio's Bluetooth belongs to Bluepad32 (module 'ds4').
set(IDF_TARGET esp32)

set(SDKCONFIG_DEFAULTS
    boards/sdkconfig.base
    boards/sdkconfig.csi
    ${MICROPY_BOARD_DIR}/sdkconfig.pad
)

# Bluepad32 + BTstack as ESP-IDF components (paths set by the build script; see firmware/BUILD.md)
if(NOT DEFINED ENV{BLUEPAD32_ROOT})
    message(FATAL_ERROR "Set BLUEPAD32_ROOT to the bluepad32 checkout")
endif()
set(BLUEPAD32_ROOT $ENV{BLUEPAD32_ROOT})
set(ENV{BTSTACK_ROOT} ${BLUEPAD32_ROOT}/external/btstack)
list(APPEND EXTRA_COMPONENT_DIRS
    ${BLUEPAD32_ROOT}/src/components
    ${BLUEPAD32_ROOT}/external/btstack/port/esp32/components)

# Room for Bluetooth Classic in the same 1.8 MB app space (so the saved-data partition does not move):
# features the Servo Tester never uses are left out.
set(MICROPY_PY_BTREE OFF)
