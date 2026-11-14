# 16 Channel Servo Tester - security (SecMixin).
#  - First setup: until a new hotspot password is chosen (settings 'pwok'), every page is the setup page and only
#    hello / ping / sys / estop / master OFF / setpw are handled.
#  - Every phone message is screened (shape, numbers, password rules) and rate limited (30/s, burst 60).
#  - E-STOP is never locked and never rate limited.
from util import asyncio, sleep_ms, ticks_ms, ticks_diff

DEFAULT_PW = 'servotester'
FREE = ('hello', 'ping', 'sys', 'estop', 'setpw', 'master')    # allowed while locked (master only to switch OFF)
RATE = 30           # messages per second per phone
BURST = 60


def pw_err(pw):
    """'' if pw is acceptable as a hotspot password, else a message a person can read."""
    if not isinstance(pw, str):
        return 'The password must be text'
    if not 10 <= len(pw) <= 63:
        return 'The password must be 10 to 63 characters long'
    for ch in pw:
        if not ' ' <= ch <= '~':
            return 'Use only plain letters, digits and symbols (no accents or emoji)'
    if pw == DEFAULT_PW:
        return 'Choose a password different from the default one'
    return ''


def finite(v):
    return isinstance(v, (int, float)) and not isinstance(v, bool) and v == v and v - v == 0


class SecMixin:
    def locked(self):
        # The simulator / tests can run unlocked by giving their hw object  locked = False.
        return not self.s.get('pwok') and getattr(self.hw, 'locked', True)

    def page_for(self, path):
        if self.locked() and (path in ('/', '/index.html', '/cal', '/cal.html', '/pad', '/pad.html') or path.startswith('/a/')):
            return 'setup.html'
        if path in ('/cal', '/cal.html'):
            return 'cal.html'
        if path in ('/pad', '/pad.html'):
            return 'pad.html'
        if path in ('/setup', '/setup.html'):
            return 'setup.html'
        return None

    def warn(self, cl, msg):
        # at most one warning toast per phone every 2 s, so a flood cannot also flood the phone with toasts
        now = ticks_ms()
        if ticks_diff(now, getattr(cl, 'wt', now - 5000)) >= 2000:
            cl.wt = now
            self.toast(cl, msg, 'err')

    def screen(self, cl, m):
        """Called by server.py for every WebSocket message BEFORE it is handled. False = drop it."""
        if not isinstance(m, dict):
            return False
        t = m.get('t')
        if not isinstance(t, str) or not 0 < len(t) <= 16:
            return False
        if t == 'estop':
            return True
        if self.locked() and t == 'master' and m.get('on', True):
            self.warn(cl, 'Set a new Wi-Fi password first')
            return False
        if t == 'set' and not finite(m.get('v')):
            self.warn(cl, 'Value must be a number')
            return False
        if t == 'setp' and not finite(m.get('p')):
            self.warn(cl, 'Position must be a number')
            return False
        if t == 'drv':
            d = m.get('d')
            if not isinstance(d, dict):
                return False
            d.pop('pwok', None)                 # only setpw / the BOOT-button recovery change this
            d.pop('open', None)
            if 'pw' in d:
                e = pw_err(d['pw'])
                if e:
                    self.warn(cl, e)
                    return False
        return True

    def allow(self, cl, t):
        """Called by app.on_msg before a handler runs: E-STOP always, then rate limit, then the first-setup lock."""
        if t in ('estop', 'cal_stop', 'cal_cancel'):    # stopping is never rate limited
            return True
        now = ticks_ms()
        tok = getattr(cl, 'tok', BURST)
        last = getattr(cl, 'tt', now)
        tok = min(BURST, tok + ticks_diff(now, last) * RATE / 1000)
        cl.tt = now
        if tok < 1:
            cl.tok = tok
            self.warn(cl, 'Too many commands - slow down')
            return False
        cl.tok = tok - 1
        if self.locked() and t not in FREE:
            self.warn(cl, 'Set a new Wi-Fi password first')
            return False
        return True

    def m_setpw(self, cl, m):
        pw = m.get('pw')
        e = pw_err(pw)
        if not e and pw != m.get('pw2'):
            e = 'The two passwords are different'
        if e:
            cl.send({'t': 'setpw', 'ok': False, 'e': e})
            return
        self.s['pw'] = pw
        self.s['pwok'] = True
        self.save_now('settings')
        self.log('hotspot password changed - restarting the Wi-Fi')
        cl.send({'t': 'setpw', 'ok': True, 'e': ''})
        asyncio.create_task(self.sec_reboot(2500))

    def reset_password(self):
        """BOOT button held 5 s right after power-up: back to the default password and the first-setup lock."""
        self.s['pw'] = DEFAULT_PW
        self.s['pwok'] = False
        self.save_now('settings')
        self.log('BOOT held at start-up: hotspot password reset to the default')
        asyncio.create_task(self.sec_reboot(1000))

    async def sec_reboot(self, ms):
        await sleep_ms(ms)
        try:
            self.store.flush()
        except Exception:
            pass
        self.hw.reboot()
