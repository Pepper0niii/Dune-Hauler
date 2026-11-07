import sys, machine, esp32, network
from machine import Pin
from time import sleep_ms

print("MicroPython", sys.version)
print("Chip freq MHz:", machine.freq() // 1000000)
print("Internal temp (F):", esp32.raw_temperature())
mac = network.WLAN(network.STA_IF).config('mac')
print("STA MAC:", ':'.join('%02x' % b for b in mac))

# Onboard LED is on GPIO2 on most ESP32 dev boards (unverified on this one)
led = Pin(2, Pin.OUT)
for _ in range(6):
    led.value(not led.value())
    sleep_ms(250)
print("hello from Project Clamp")
