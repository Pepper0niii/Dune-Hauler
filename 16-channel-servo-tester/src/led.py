# Status LED (the blue "D2" LED = GPIO2 on most ESP32 dev boards; the red PWR LED is hard-wired to 3V3 and cannot
# be controlled).  The pattern tells you the health of the whole chain at a glance:
#   boot     very fast flicker      starting up
#   nowifi   slow blink (1 s)       hotspot is up, no phone has joined it
#   nopage   double blink           a phone joined the Wi-Fi but the web page / server link is not open
#   fault    triple fast blink      page is connected but the PCA9685 driver board is NOT found
#   ok       SOLID                  everything good: Wi-Fi + page connected + driver found
#   live     solid, brief dip       as ok, and at least one channel output is ON
#   safe     long-short flash       SAFE MODE: the board crashed repeatedly at start-up and came up without the boot profile
#   off      dark                   LED disabled in Settings
from util import asyncio, wait_ms

PATTERNS = {
    'safe': ((1, 150), (0, 150), (1, 600), (0, 100)),
    'off': ((0, 1000),),
    'boot': ((1, 60), (0, 60)),
    'nowifi': ((1, 500), (0, 500)),
    'nopage': ((1, 120), (0, 120), (1, 120), (0, 740)),
    'fault': ((1, 100), (0, 100), (1, 100), (0, 100), (1, 100), (0, 600)),
    'ok': ((1, 1000),),
    'live': ((1, 2800), (0, 120)),
}
TICK = 50


class LedMixin:
    booted = False
    led_name = 'boot'
    safe = False
    wifi_n = 0              # devices joined to the hotspot (refreshed once a second by the house loop)

    def led_state(self):
        if not self.s['led']:
            return 'off'
        if not self.booted:
            return 'boot'
        if self.safe:
            return 'safe'
        if any(c.alive for c in self.srv.clients):
            if not self.drv.present:
                return 'fault'
            return 'live' if any(c['en'] for c in self.ch) else 'ok'
        return 'nopage' if self.wifi_n else 'nowifi'

    def led_refresh(self, _=None):
        self.led_ev.set()   # hub subscriber: something relevant changed, re-pick the pattern now

    async def led_loop(self):
        t = 0
        last = None
        wait = TICK
        while True:
            try:
                n = self.led_state()
                if n != self.led_name:
                    self.led_name, t = n, 0
                pat = PATTERNS[n]
                p = t % sum(ms for _, ms in pat)
                for on, ms in pat:
                    if p < ms:
                        break
                    p -= ms
                wait = ms - p       # time left in this step: sleep until it ends or until the hub wakes us
                if on != last:
                    last = on
                    f = getattr(self.hw, 'led', None)
                    s = self.s
                    if f and s['ledp'] not in (s['sda'], s['scl'], s['oe']):   # never fight the I2C / OE pins
                        f(s['ledp'], on)
            except Exception as e:
                print('led:', repr(e))
            wait = max(TICK, wait)
            if await wait_ms(self.led_ev, wait):
                self.led_ev.clear()
            else:
                t += wait