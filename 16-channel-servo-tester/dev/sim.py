"""Desktop simulator: runs the exact firmware code on CPython with a fake PCA9685.
Usage:  python dev/sim.py [port]      then open http://localhost:8080/
"""
import os, sys, asyncio

HERE = os.path.dirname(os.path.abspath(__file__))
SRC = os.path.join(HERE, '..', 'src')
sys.path.insert(0, SRC)
import app as appmod  # noqa: E402


class FakeI2C:
    def __init__(self, present=True):
        self.regs = bytearray(256)
        self.regs[0] = 0x11
        self.present = present

    def _chk(self):
        if not self.present:
            raise OSError(19)

    def writeto_mem(self, addr, reg, data):
        self._chk()
        for i, b in enumerate(data):
            self.regs[(reg + i) & 0xFF] = b

    def readfrom_mem(self, addr, reg, n):
        self._chk()
        return bytes(self.regs[reg:reg + n])

    def writeto(self, addr, data):
        pass

    def scan(self):
        return [0x40, 0x70] if self.present else []

    def pwm(self, ch):
        b = self.regs[6 + 4 * ch: 10 + 4 * ch]
        return b[0] | (b[1] << 8), b[2] | (b[3] << 8)


class SimHw:
    locked = '--lock' in sys.argv    # simulator/tests skip the first-setup lock; run sim.py --lock to see it
    def __init__(self):
        self.bus = FakeI2C(present='--nodrv' not in sys.argv)

    def i2c(self, sda, scl, freq):
        return self.bus

    def oe(self, pin, on):
        pass

    def wifi(self, s, ssid):
        print('[sim] Wi-Fi AP "%s" (password %s)' % (ssid, s['pw']))

    def mem(self):
        return 99999

    def reboot(self):
        print('[sim] reboot requested')


if __name__ == '__main__':
    port = int(next((a for a in sys.argv[1:] if a.isdigit()), 8080))
    data = os.path.join(HERE, 'data')
    a = appmod.App(SimHw(), data, os.path.join(SRC, 'www'), port=port, captive=False)
    asyncio.run(a.main())
