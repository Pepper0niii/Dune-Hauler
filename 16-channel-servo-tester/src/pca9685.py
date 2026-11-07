# PCA9685 16-channel 12-bit PWM driver (I2C). Exposes every feature of the chip:
# prescale/frequency, MODE1/MODE2 bits, per-channel ON/OFF counts, full-on/full-off,
# ALL_LED registers, sleep/restart, software reset, all-call.
from util import sleep_us

MODE1 = 0x00
MODE2 = 0x01
ALLCALLADR = 0x05
LED0_ON_L = 0x06
ALL_LED_ON_L = 0xFA
PRESCALE = 0xFE

# MODE1 bits
RESTART = 0x80
EXTCLK = 0x40
AI = 0x20
SLEEP = 0x10
ALLCALL = 0x01
# MODE2 bits
INVRT = 0x10
OCH = 0x08
OUTDRV = 0x04
FULL = 0x1000


class PCA9685:
    def __init__(self, i2c, addr=0x40):
        self.i2c = i2c
        self.addr = addr
        self.present = False
        self.sleeping = False
        self.errors = 0
        self.prescale = 121
        self.mode2 = OUTDRV
        self.allcall = True

    # ---- low level ----
    def _w(self, reg, data):
        self.i2c.writeto_mem(self.addr, reg, bytes(data))

    def _r(self, reg, n=1):
        return self.i2c.readfrom_mem(self.addr, reg, n)

    def probe(self):
        try:
            self._r(MODE1, 1)
            self.present = True
        except OSError:
            self.present = False
        return self.present

    def scan(self):
        try:
            return self.i2c.scan()
        except Exception:
            return []

    # ---- configuration ----
    def configure(self, prescale, outdrv=True, invrt=False, outne=0, och=False, allcall=True):
        """Full (re)initialisation. Leaves outputs untouched (use all_off() if wanted)."""
        self.mode2 = (OUTDRV if outdrv else 0) | (INVRT if invrt else 0) | (OCH if och else 0) | (outne & 3)
        self.allcall = allcall
        self._w(MODE1, [SLEEP | (ALLCALL if allcall else 0)])       # sleep so prescale can be written
        self._w(MODE2, [self.mode2])
        self._w(PRESCALE, [prescale])
        self.prescale = prescale
        self._w(MODE1, [AI | (ALLCALL if allcall else 0)])           # wake, auto-increment on
        sleep_us(600)
        self._w(MODE1, [RESTART | AI | (ALLCALL if allcall else 0)])  # restart PWM
        self.sleeping = False
        self.present = True

    def set_prescale(self, prescale):
        old = self._r(MODE1, 1)[0]
        self._w(MODE1, [(old & 0x7F) | SLEEP])
        self._w(PRESCALE, [prescale])
        self._w(MODE1, [old & ~SLEEP & 0xFF])
        sleep_us(600)
        self._w(MODE1, [(old & ~SLEEP & 0xFF) | RESTART | AI])
        self.prescale = prescale
        self.sleeping = False

    def sleep(self, on):
        m = self._r(MODE1, 1)[0]
        if on:
            self._w(MODE1, [(m & 0x7F) | SLEEP])
        else:
            self._w(MODE1, [m & ~SLEEP & 0xFF])
            sleep_us(600)
            self._w(MODE1, [(m & ~SLEEP & 0xFF) | RESTART])
        self.sleeping = bool(on)

    def soft_reset(self):
        """General-call software reset (SWRST): resets every PCA9685 on the bus."""
        self.i2c.writeto(0x00, b'\x06')
        sleep_us(1000)

    # ---- outputs ----
    def set_pwm(self, ch, on, off):
        base = LED0_ON_L + 4 * ch
        self._w(base, [on & 0xFF, (on >> 8) & 0x1F, off & 0xFF, (off >> 8) & 0x1F])

    def full_off(self, ch):
        self.set_pwm(ch, 0, FULL)

    def full_on(self, ch):
        self.set_pwm(ch, FULL, 0)

    def all_off(self):
        self._w(ALL_LED_ON_L, [0, 0, 0, 0x10])

    def read_pwm(self, ch):
        b = self._r(LED0_ON_L + 4 * ch, 4)
        return (b[0] | (b[1] << 8)), (b[2] | (b[3] << 8))
