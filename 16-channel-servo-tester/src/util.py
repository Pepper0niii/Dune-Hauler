# Compatibility helpers so the same code runs on MicroPython (ESP32) and CPython (simulator).
import sys, time

MP = sys.implementation.name == 'micropython'

try:
    import asyncio
except ImportError:
    import uasyncio as asyncio

if MP:
    ticks_ms = time.ticks_ms
    ticks_diff = time.ticks_diff
    sleep_us = time.sleep_us
else:
    def ticks_ms():
        return int(time.monotonic() * 1000)

    def ticks_diff(a, b):
        return a - b

    def sleep_us(u):
        time.sleep(u / 1e6)


async def sleep_ms(n):
    await asyncio.sleep(n / 1000)


def clamp(x, lo, hi):
    return lo if x < lo else hi if x > hi else x
