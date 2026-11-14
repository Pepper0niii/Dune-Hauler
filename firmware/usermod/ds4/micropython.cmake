# ds4 user C module (PS4 controller). Needs BLUEPAD32_ROOT (the bluepad32 checkout, BTstack patched); see firmware/BUILD.md.
set(BP32 $ENV{BLUEPAD32_ROOT})
set(BTS ${BP32}/external/btstack)
add_library(usermod_ds4 INTERFACE)
target_sources(usermod_ds4 INTERFACE ${CMAKE_CURRENT_LIST_DIR}/ds4.c)
target_include_directories(usermod_ds4 INTERFACE
    ${CMAKE_CURRENT_LIST_DIR}
    ${BP32}/src/components/bluepad32/include
    ${BTS}/src ${BTS}/src/classic ${BTS}/src/ble ${BTS}/src/ble/gatt-service ${BTS}/src/le-audio
    ${BTS}/platform/freertos ${BTS}/platform/embedded ${BTS}/chipset/zephyr
    ${BTS}/port/esp32/components/btstack/include ${BTS}/port/esp32/components/btstack_config/include
    ${BTS}/3rd-party/hxcmod-player ${BTS}/3rd-party/hxcmod-player/mods ${BTS}/3rd-party/bluedroid/decoder/include
    ${BTS}/3rd-party/bluedroid/encoder/include ${BTS}/3rd-party/lc3-google/include ${BTS}/3rd-party/md5
    ${BTS}/3rd-party/yxml)
target_link_libraries(usermod INTERFACE usermod_ds4)
