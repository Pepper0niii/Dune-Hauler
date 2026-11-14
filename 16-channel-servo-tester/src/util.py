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
    ticks_add = time.ticks_add
    sleep_us = time.sleep_us
else:
    def ticks_ms():
        return int(time.monotonic() * 1000)

    def ticks_diff(a, b):
        return a - b

    def ticks_add(a, b):
        return a + b

    def sleep_us(u):
        time.sleep(u / 1e6)


async def sleep_ms(n):
    await asyncio.sleep(n / 1000)


async def wait_ms(ev, ms):
    """Wait until the Event is set or `ms` pass. Returns True if it was set. No polling: the task just sleeps."""
    try:
        if MP:
            await asyncio.wait_for_ms(ev.wait(), ms)
        else:
            await asyncio.wait_for(ev.wait(), ms / 1000)
        return True
    except Exception:
        return False


def clamp(x, lo, hi):
    return lo if x < lo else hi if x > hi else x
