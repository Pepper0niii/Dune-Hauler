# ESP32 hardware notes

Facts about the board this project was developed and tested on, and about ESP32 boards in general.
(Device-specific identifiers such as MAC addresses are deliberately not recorded here.)

## Tested board

- Classic **ESP32-D0WD-V3** module (ESP32-WROOM-32), 4 MB flash, DIO 40 MHz
- USB-serial chip **CH340** (USB ID `1A86:7523`), appears as a COM port on Windows (COM5 on the dev machine)
- Shipped with Espressif **AT** firmware (erased when MicroPython is flashed)
- **No auto-reset into download mode.** Flashing needs BOOT held while esptool says `Connecting...`, or the manual
  routine in [GETTING-STARTED.md](GETTING-STARTED.md#if-it-sits-on-connecting). Reliable flashing: short data
  cable straight into the PC, 115200 baud.
- Firmware: **MicroPython ESP32_GENERIC `20260824-v1.29.0`**, written at flash offset `0x1000`
- PCA9685 on I2C: SDA `GPIO21`, SCL `GPIO22`, address `0x40`, 400 kHz

## Numbers worth remembering

| Item | Value |
|---|---|
| PCA9685 resolution | 12 bit (4096 counts per period) |
| 50 Hz period | 20 ms, prescale 121, about 4.88 us per count |
| Servo pulse | about 500-2500 us extremes, 1000-2000 us typical |
| ESP32 Wi-Fi | 2.4 GHz only |
| Free RAM after boot (with Clamp add-on) | about 83 KB |
| Free flash after install | about 1.7 MB |

## Using a different ESP32 board

Other classic ESP32 dev boards should work. S2/S3/C3 boards need a different MicroPython firmware file and may need other
I2C pins (set them in *Driver > I2C*); they have not been tested. If your board is flashed with a different file,
pass it to the script: put the `.bin` in a `firmware` folder and give `flash.ps1` its `-Version`, or flash it with
esptool yourself at the offset the MicroPython download page lists for that chip (classic ESP32: `0x1000`).
