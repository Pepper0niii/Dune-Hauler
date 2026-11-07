# 16 Channel Servo Tester - entry point on the ESP32 (runs automatically at boot).
import gc, sys
import machine, network
from util import asyncio


class Hw:
    """ESP32 hardware glue used by app.App."""

    def i2c(self, sda, scl, freq):
        return machine.I2C(0, scl=machine.Pin(scl), sda=machine.Pin(sda), freq=freq)

    def oe(self, pin, on):
        # PCA9685 OE is active-low: LOW = outputs enabled, HIGH = outputs high-impedance
        if pin >= 0:
            machine.Pin(pin, machine.Pin.OUT).value(0 if on else 1)

    def wifi(self, s, ssid):
        ap = network.WLAN(network.AP_IF)
        ap.active(False)
        ap.active(True)
        pw = s['pw'] if len(s['pw']) >= 8 else 'servotester'
        kw = dict(essid=ssid, channel=s['wch'], hidden=bool(s['hide']))
        if s['open']:
            kw['authmode'] = network.AUTH_OPEN
        else:
            kw.update(authmode=network.AUTH_WPA2_PSK, password=pw)
        try:
            kw['max_clients'] = 6
            ap.config(**kw)
        except (ValueError, OSError):
            kw.pop('max_clients', None)
            ap.config(**kw)
        ap.ifconfig(('192.168.4.1', '255.255.255.0', '192.168.4.1', '192.168.4.1'))
        try:
            network.hostname('servo-tester')
        except Exception:
            pass

    def mem(self):
        return gc.mem_free()

    def reboot(self):
        machine.reset()


def run():
    gc.collect()
    import app
    a = app.App(Hw(), '/data', '/www')
    gc.collect()
    asyncio.run(a.main())


try:
    run()
except KeyboardInterrupt:
    print('stopped (Ctrl-C). Type "import main" to restart.')
except Exception as e:
    sys.print_exception(e)
    print('16 Channel Servo Tester crashed - rebooting in 5 s')
    import time
    time.sleep(5)
    machine.reset()
