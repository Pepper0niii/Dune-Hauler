"""Status-LED tests: the D2 LED pattern follows boot / Wi-Fi joined / page connected / driver present / outputs on."""
import os, sys, shutil, asyncio
HERE = os.path.dirname(os.path.abspath(__file__))
SRC = os.path.join(HERE, '..', 'src')
sys.path.insert(0, SRC)
sys.path.insert(0, HERE)
import app as appmod
from sim import SimHw

DATA = os.path.join(HERE, 'testdata_led')
fails = []


def check(name, cond, extra=''):
    print(('PASS ' if cond else 'FAIL ') + name + (' ' + str(extra) if not cond else ''))
    if not cond:
        fails.append(name)


class LedHw(SimHw):
    def __init__(self, *a):
        SimHw.__init__(self, *a)
        self.log = []
        self.st = 0

    def led(self, pin, on):
        self.log.append((pin, on))

    def stations(self):
        return self.st


class FakeClient:
    alive = True


async def main():
    shutil.rmtree(DATA, ignore_errors=True)
    hw = LedHw()
    a = appmod.App(hw, DATA, os.path.join(SRC, 'www'), port=8098, captive=False)
    check('boot state before server is up', a.led_state() == 'boot')
    a.booted = True
    check('waiting for Wi-Fi device', a.led_state() == 'nowifi')
    a.wifi_n = 1
    check('Wi-Fi joined, page not open', a.led_state() == 'nopage')
    a.srv.clients.append(FakeClient()) if isinstance(a.srv.clients, list) else a.srv.clients.add(FakeClient())
    a.drv.present = True
    check('all good = ok (solid)', a.led_state() == 'ok')
    a.ch[0]['en'] = True
    check('output on = live', a.led_state() == 'live')
    a.drv.present = False
    check('driver missing = fault', a.led_state() == 'fault')
    a.s['led'] = False
    check('disabled in settings = off', a.led_state() == 'off')
    a.s['led'] = True
    a.drv.present = True

    # the loop really drives the pin: solid for ok, blinking for nowifi
    task = asyncio.create_task(a.led_loop())
    await asyncio.sleep(0.4)
    check('solid when all good', hw.log and hw.log[-1] == (2, 1) and len(hw.log) == 1, hw.log)
    a.srv.clients.clear()
    a.wifi_n = 0
    a.led_refresh()
    hw.log.clear()
    await asyncio.sleep(1.3)
    check('slow blink when nobody joined', len(hw.log) >= 2 and {x[1] for x in hw.log} == {0, 1}, hw.log)
    a.safe = True
    a.led_refresh()
    await asyncio.sleep(0.2)
    check('safe mode pattern', a.led_state() == 'safe')
    a.safe = False
    a.s['ledp'] = a.s['sda']
    a.led_refresh()
    hw.log.clear()
    await asyncio.sleep(1.2)
    check('never drives the SDA pin', hw.log == [], hw.log)
    task.cancel()
    shutil.rmtree(DATA, ignore_errors=True)
    print('\n%d FAILED' % len(fails) if fails else '\nALL PASSED')
    sys.exit(1 if fails else 0)


asyncio.run(main())
