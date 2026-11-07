# ESP board notes

- Detected on COM5 as USB-SERIAL CH340 (VID_1A86 PID_7523)
- Chip: classic ESP32 (WROOM-32), 4 MB flash, DIO 40 MHz
- Original firmware: Espressif AT ("Bin version(Wroom32):1.1.2", ESP-IDF v3.0.3)
- STA MAC 6c:c8:40:5d:5b:7c, AP MAC 6c:c8:40:5d:5b:7d
- Board has no auto-reset into download mode: hold BOOT while esptool says "Connecting..."
- Target firmware: MicroPython ESP32_GENERIC v1.29.0 (flashed at 0x1000)
