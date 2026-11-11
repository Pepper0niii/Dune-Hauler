# 16 Channel Servo Tester: MicroPython ESP32_GENERIC + ROMFS (see mpconfigboard.h).
include(boards/mpconfigboard_esp32_common.cmake)

list(APPEND SDKCONFIG_DEFAULTS
    boards/sdkconfig.csi
    ${MICROPY_BOARD_DIR}/sdkconfig.romfs)
