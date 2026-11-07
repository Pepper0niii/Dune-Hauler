# Runs ON the ESP32 (via: mpremote connect COMx run dev/board_check.py). Checks that the app code compiles under
# MicroPython and that the add-on scan / profile seeding work against the real flash file system.
import gc, os, sys

print('micropython', sys.version)
import app


class Hw:
    def i2c(self, *a):
        return None

    def oe(self, *a):
        pass

    def wifi(self, *a):
        pass

    def mem(self):
        return gc.mem_free()

    def reboot(self):
        pass


gc.collect()
before = gc.mem_free()
a = app.App(Hw(), '/data', '/www')
gc.collect()
print('addons  :', sorted(a.addons))
print('profiles:', sorted(a.profiles))
print('seeded  :', a.seeded)
print('free RAM: %d KB before, %d KB after' % (before // 1024, gc.mem_free() // 1024))
print('flash   : %d KB free' % a.store.free_kb())
ok = 'clamp' in a.addons and 'Project Clamp v18' in a.profiles
print('RESULT  :', 'OK' if ok else 'PROBLEM')
