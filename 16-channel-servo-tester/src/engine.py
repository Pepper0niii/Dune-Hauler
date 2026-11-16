# Channel model + real-time engine for the 16 Channel Servo Tester.
# Values are stored in the channel's own units:
#   servo: pulse width in microseconds   pwm: duty percent 0..100
#   raw:   12-bit counts 0..4096         dig: 0 / 1
import math
from util import ticks_ms, ticks_diff, clamp
import limits

NCH = 16
OSC = 25000000.0
MODES = ('servo', 'pwm', 'raw', 'dig')
DEF = {
    'servo': (500, 2500, 1500),   # min, max, center
    'pwm': (0, 100, 0),
    'raw': (0, 4096, 0),
    'dig': (0, 1, 0),
}

DEFAULT_SETTINGS = {
    'freq': 50.0, 'osc': 1.0, 'addr': 0x40, 'sda': 21, 'scl': 22, 'i2cf': 400000, 'oe': -1,
    'outdrv': True, 'invrt': False, 'outne': 0, 'allcall': True, 'och': False,
    'boot': 'off', 'bootp': '', 'fs': 0, 'master': True,
    'pw': 'servotester', 'pwok': False, 'wch': 6, 'hide': False,
    'theme': 'dark', 'acc': 175, 'units': 'us', 'act': '', 'led': True, 'ledp': 2,
    'btn': 0, 'idle': 0, 'rveven': True,
}
SETTINGS_SCHEMA = {
    'freq': ('f', 24, 1526), 'osc': ('f', 0.8, 1.2), 'addr': ('i', 0x08, 0x77), 'sda': ('i', 0, 39),
    'scl': ('i', 0, 39), 'i2cf': ('e', (100000, 400000, 1000000)), 'oe': ('i', -1, 39),
    'outdrv': ('b',), 'invrt': ('b',), 'outne': ('i', 0, 3), 'allcall': ('b',), 'och': ('b',),
    'boot': ('e', ('off', 'restore', 'profile')), 'bootp': ('s', 24), 'fs': ('i', 0, 3600),
    'pw': ('s', 63), 'pwok': ('b',), 'wch': ('i', 1, 11), 'hide': ('b',),   # pwok: first-setup password chosen (sec.py)
    'theme': ('e', ('dark', 'light')), 'acc': ('i', 0, 360), 'units': ('e', ('us', 'deg', 'pct')),
    'led': ('b',), 'ledp': ('i', 0, 39),    # status LED on/off and its GPIO (D2 = GPIO2 on most ESP32 dev boards)
    'btn': ('i', -1, 39),                   # GPIO of a button that works as a hardware E-STOP (0 = BOOT button, -1 = none)
    'idle': ('i', 0, 720),                  # minutes without any change before all outputs switch off (0 = never)
    'rveven': ('b',),                       # v3.3: reversed joints move at the same real speed on both sides of home
    'act': ('s', 24),          # name of the profile that is currently loaded ('' = none)
}
# Channel keys that make up a channel's saved setup (live state en / v / sw is not part of a profile's identity)
CFG_KEYS = ('n', 'm', 'mn', 'mx', 'c', 'fmn', 'fmx', 'tt', 'rv', 'tr', 'a0', 'a1', 'sa', 'ph', 'g', 'gi', 'swp', 'swl', 'swh', 'swph',
            'swf', 'pr')
DRV_KEYS = ('freq', 'osc', 'outdrv', 'invrt', 'outne', 'allcall', 'och')
CH_SCHEMA = {
    # min / home / max / factory limits are NOT here on purpose: only limits.set_limits() changes them
    'n': ('s', 24), 'm': ('e', MODES), 'tt': ('f', 0, 600), 'rv': ('b',), 'tr': ('f', -1000, 1000),
    'a0': ('f', 0, 5000), 'a1': ('f', 0, 5000), 'sa': ('f', 1, 3600), 'ph': ('i', 0, 4095),
    'g': ('i', 0, 8), 'gi': ('b',), 'sw': ('b',), 'swp': ('f', 0.2, 600), 'swl': ('f', 0, 1),
    'swh': ('f', 0, 1), 'swph': ('f', 0, 1), 'swf': ('e', ('tri', 'sin', 'saw', 'sq')), 'pr': ('s', 24),
}

# Built-in servo / device presets (read-only). Users can add their own.
BUILTIN_PRESETS = {
    'Micro servo SG90 / MG90S': {'m': 'servo', 'mn': 500, 'mx': 2400, 'c': 1450, 'a0': 500, 'a1': 2400, 'sa': 180},
    'Standard servo 1000-2000': {'m': 'servo', 'mn': 1000, 'mx': 2000, 'c': 1500, 'a0': 1000, 'a1': 2000, 'sa': 90},
    'Wide servo MG996R / MG995': {'m': 'servo', 'mn': 500, 'mx': 2500, 'c': 1500, 'a0': 500, 'a1': 2500, 'sa': 180},
    'Digital servo 333 Hz': {'m': 'servo', 'mn': 800, 'mx': 2200, 'c': 1500, 'a0': 800, 'a1': 2200, 'sa': 90, 'f': 333},
    'Continuous rotation (stop 1500)': {'m': 'servo', 'mn': 1000, 'mx': 2000, 'c': 1500, 'a0': 1000, 'a1': 2000, 'sa': 2},
    'ESC two-way (brake/reverse)': {'m': 'servo', 'mn': 1000, 'mx': 2000, 'c': 1500, 'a0': 1000, 'a1': 2000, 'sa': 2},
    'ESC one-way (drone/fan)': {'m': 'servo', 'mn': 1000, 'mx': 2000, 'c': 1000, 'a0': 1000, 'a1': 2000, 'sa': 1},
    'LED dimmer 0-100%': {'m': 'pwm', 'mn': 0, 'mx': 100, 'c': 0, 'f': 1000},
    'Motor driver PWM': {'m': 'pwm', 'mn': 0, 'mx': 100, 'c': 0, 'f': 1000},
    'Relay / on-off switch': {'m': 'dig', 'mn': 0, 'mx': 1, 'c': 0},
    'Raw 12-bit counts': {'m': 'raw', 'mn': 0, 'mx': 4096, 'c': 0},
}

OFF = 0         # signature: output full-off
FULLON = 1      # signature: full-on


def flip(c, v):
    # Reverse: mirror v around neutral 'c', each side scaled so min..neutral..max maps exactly onto max..neutral..min
    # (applying it twice gives v back). With neutral not strictly inside min..max: plain mirror of the range.
    lo, h, hi = c['mn'], c['c'], c['mx']
    if lo < h < hi:
        return h - (v - h) * (h - lo) / (hi - h) if v >= h else h + (h - v) * (hi - h) / (h - lo)
    return lo + hi - v


def new_channel(mode='servo'):
    mn, mx, c = DEF[mode]
    return {'n': '', 'en': False, 'm': mode, 'v': c, 'mn': mn, 'mx': mx, 'c': c, 'fmn': mn, 'fmx': mx, 'tt': 0, 'rv': False,
            'tr': 0, 'a0': 500, 'a1': 2500, 'sa': 180, 'ph': 0, 'g': 0, 'gi': False, 'sw': False,
            'swp': 4.0, 'swl': 0.0, 'swh': 1.0, 'swph': 0.0, 'swf': 'tri', 'pr': ''}


def clean(d, schema):
    """Validate/coerce a dict of changes against a schema; unknown keys are dropped."""
    out = {}
    for k, v in d.items():
        sc = schema.get(k)
        if not sc:
            continue
        t = sc[0]
        try:
            if t == 'b':
                out[k] = bool(v)
            elif t == 'f':
                out[k] = round(clamp(float(v), sc[1], sc[2]), 3)
            elif t == 'i':
                out[k] = int(clamp(int(float(v)), sc[1], sc[2]))
            elif t == 's':
                out[k] = str(v)[:sc[1]]
            elif t == 'e':
                if v in sc[1]:
                    out[k] = v
                elif isinstance(sc[1][0], int) and int(v) in sc[1]:
                    out[k] = int(v)
        except (ValueError, TypeError):
            pass
    return out


class Engine:
    def __init__(self, drv, settings, chans):
        self.drv = drv
        self.s = settings
        self.ch = chans
        self.cur = [float(c['v']) for c in chans]
        self.vel = [0.0] * NCH
        self.last = [None] * NCH
        self.master = bool(settings.get('master', True))
        self.sw_t0 = ticks_ms()
        self.t_last = ticks_ms()
        self.changed = self.dirty = True
        self.oe_hook = None
        self.bad = []
        self.recalc()

    # ---- timing math ----
    def recalc(self):
        osc = OSC * self.s['osc']
        self.prescale = int(clamp(round(osc / (4096.0 * self.s['freq'])) - 1, 3, 255))
        self.freq_act = osc / (4096.0 * (self.prescale + 1))
        self.tick_us = (self.prescale + 1) * 1e6 / osc
        self.last = [None] * NCH

    def phys(self, i, v=None):
        """The real output value for value v (default: where the channel is now), clipped to min..max.
        Reverse mirrors it around NEUTRAL (home): neutral stays neutral, the min end becomes the max end."""
        c = self.ch[i]
        v = clamp(self.cur[i] if v is None else v, c['mn'], c['mx'])
        return flip(c, v) if c['rv'] else v

    def move_by(self, i, v, d):
        """Value v moved by d (sign = the direction of the value). v3.3: with Reverse on, the mirror is scaled per side
        of home, so on the short side one value-us is less than one real us and the joint slowed down near that end.
        With the 'rveven' setting (default on) d is REAL travel instead: the same speed all the way."""
        c = self.ch[i]
        if not c['rv'] or not self.s.get('rveven', True):
            return v + d
        lo, hi = c['mn'], c['mx']
        return flip(c, clamp(flip(c, clamp(v, lo, hi)) - d, lo, hi))   # reversed: value up = real pulse down

    def keep_still(self, i, change):
        """Run change() (it may change limits or reverse) without the joint moving: the real output stays where it
        is (clipped to the new limits). Used by calibration so a window change or a Reverse tap never jumps."""
        c = self.ch[i]
        p, q = self.phys(i), self.phys(i, c['v'])
        change()
        c = self.ch[i]
        back = (lambda x: flip(c, clamp(x, c['mn'], c['mx']))) if c['rv'] else (lambda x: x)
        self.cur[i] = self.clampv(i, back(p))
        c['v'] = self.clampv(i, back(q))
        self.vel[i] = 0.0
        self.last[i] = None
        self.changed = self.dirty = True

    def counts(self, i):
        c = self.ch[i]
        m = c['m']
        lo, hi = c['mn'], c['mx']
        v = self.phys(i)                              # every pulse is clipped to the saved limits, always
        if m == 'servo':
            t = clamp(v + c['tr'], lo, hi) / self.tick_us    # trim can never push a pulse past min / max
        elif m == 'pwm':
            t = v * 40.96
        elif m == 'raw':
            t = v
        else:
            t = 4096 if v >= 0.5 else 0
        return int(clamp(int(t + 0.5), 0, 4096))

    def signature(self, i):
        c = self.ch[i]
        if not (c['en'] and self.master):
            return OFF
        t = self.counts(i)
        if t <= 0:
            return OFF
        if t >= 4096:
            return FULLON
        return (c['ph'], (c['ph'] + t) & 0xFFF)

    def write(self, i, force=False):
        sig = self.signature(i)
        if sig == self.last[i] and not force:
            return
        self.last[i] = sig
        if not self.drv.present:
            return
        try:
            if sig == OFF:
                self.drv.full_off(i)
            elif sig == FULLON:
                self.drv.full_on(i)
            else:
                self.drv.set_pwm(i, sig[0], sig[1])
        except OSError:
            self.drv.present = False
            self.drv.errors += 1

    def write_all(self):
        self.last = [None] * NCH
        for i in range(NCH):
            self.write(i, True)

    # ---- real-time loop step ----
    def target(self, i, now):
        c = self.ch[i]
        if c['sw'] and c['m'] != 'dig' and c['en']:
            x = (ticks_diff(now, self.sw_t0) / 1000.0 / c['swp'] + c['swph']) % 1.0
            f = c['swf']
            if f == 'tri':
                p = 2 * x if x < 0.5 else 2 - 2 * x
            elif f == 'sin':
                p = 0.5 - 0.5 * math.cos(2 * math.pi * x)
            elif f == 'saw':
                p = x
            else:
                p = 1.0 if x < 0.5 else 0.0
            p = c['swl'] + (c['swh'] - c['swl']) * p
            return c['mn'] + p * (c['mx'] - c['mn']), True
        return c['v'], False

    def tick(self):
        now = ticks_ms()
        dt = ticks_diff(now, self.t_last) / 1000.0
        self.t_last = now
        # Returns True while anything is still moving (the app then ticks again in 20 ms; otherwise it sleeps until
        # the hub announces a change). A channel's PWM signature is only recomputed when it moves or `dirty` is set
        # (every setter sets it, and the hub sets it for anything else); a switched-off channel is skipped entirely
        # once its output is known to be off.
        full = self.dirty
        self.dirty = False
        busy = False
        for i in range(NCH):
            c = self.ch[i]
            if not c['en']:
                v = c['v']
                if v != self.cur[i]:
                    self.cur[i] = v
                    self.changed = True
                self.vel[i] = 0.0
                if self.last[i] != OFF:
                    self.write(i)
                continue
            tgt, swp = self.target(i, now)
            cur = self.cur[i]
            if swp or c['m'] == 'dig':
                nv = tgt
                self.vel[i] = 0.0
            else:
                rng = c['mx'] - c['mn']
                sp = self.vel[i] or (rng / c['tt'] if c['tt'] > 0 and rng > 0 else 0)
                if sp > 0:
                    nv = self.move_by(i, cur, sp * dt if tgt > cur else -sp * dt)    # real speed (v3.3)
                    if (nv >= tgt) if tgt > cur else (nv <= tgt):
                        nv = tgt
                        self.vel[i] = 0.0
                else:
                    nv = tgt
            if nv != cur:
                self.cur[i] = nv
                self.changed = busy = True
                self.write(i)
            elif full or swp or self.last[i] is None:
                self.write(i)
            if swp:
                busy = True
        return busy

    # ---- setters (all clamp + keep groups in sync) ----
    def clampv(self, i, v):
        c = self.ch[i]
        v = clamp(float(v), c['mn'], c['mx'])
        if c['m'] == 'dig':
            v = 1 if v >= 0.5 else 0
        elif c['m'] == 'servo' or c['m'] == 'raw':
            v = round(v, 1)
        else:
            v = round(v, 2)
        return v

    def set_value(self, i, v, prop=True):
        c = self.ch[i]
        c['v'] = self.clampv(i, v)
        self.vel[i] = 0.0
        self.changed = self.dirty = True
        if prop and c['g']:
            rng = c['mx'] - c['mn']
            p = (c['v'] - c['mn']) / rng if rng else 0.0
            for j in range(NCH):
                o = self.ch[j]
                if j != i and o['g'] == c['g']:
                    self.set_pos(j, 1 - p if o['gi'] != c['gi'] else p, False)

    def set_pos(self, i, p, prop=True):
        c = self.ch[i]
        p = clamp(float(p), 0.0, 1.0)
        self.set_value(i, c['mn'] + p * (c['mx'] - c['mn']), prop)

    def set_en(self, ids, on):
        done = set()
        for i in ids:
            targets = [i]
            g = self.ch[i]['g']
            if g:
                targets = [j for j in range(NCH) if self.ch[j]['g'] == g]
            for j in targets:
                if j in done:
                    continue
                done.add(j)
                c = self.ch[j]
                if on and not c['en']:
                    self.cur[j] = float(c['v'])
                c['en'] = bool(on)
        self.changed = self.dirty = True

    def center(self, ids):
        for i in ids:
            self.set_value(i, self.ch[i]['c'])

    def cfg(self, i, d):
        """Apply a validated partial channel config. Returns the keys actually changed."""
        c = self.ch[i]
        cl = clean(d, CH_SCHEMA)          # limits are not in CH_SCHEMA: they only change through limits.set_limits
        if 'm' in cl and cl['m'] != c['m']:
            limits.reset(c, cl['m'])         # a mode change is a full reset of the limits to that mode's defaults
            c['tr'] = 0
            self.cur[i] = float(c['c'])
        cl.pop('m', None)
        if 'swh' in cl or 'swl' in cl:
            lo, hi = cl.get('swl', c['swl']), cl.get('swh', c['swh'])
            if lo >= hi:
                cl.pop('swl', None)
                cl.pop('swh', None)
        if 'sw' in cl and cl['sw'] and not any(o['sw'] for o in self.ch):
            self.sw_t0 = ticks_ms()
        if 'a0' in cl or 'a1' in cl:
            if cl.get('a0', c['a0']) == cl.get('a1', c['a1']):
                cl.pop('a0', None)
                cl.pop('a1', None)
        c.update(cl)
        c['v'] = self.clampv(i, c['v'])
        if 'g' in cl and cl['g'] == 0:
            c['gi'] = False
        self.changed = self.dirty = True
        self.last[i] = None
        return cl

    def sweep(self, ids, on, d=None, stag=0.0):
        d = clean(d or {}, CH_SCHEMA)
        d.pop('sw', None)
        if on and not any(o['sw'] for o in self.ch):
            self.sw_t0 = ticks_ms()
        for k, i in enumerate(ids):
            c = self.ch[i]
            c.update(d)
            if on:
                c['swph'] = round((k * stag) % 1.0, 4)
                if c['swl'] >= c['swh']:
                    c['swl'], c['swh'] = 0.0, 1.0
            c['sw'] = bool(on)
        self.changed = self.dirty = True

    def apply_preset(self, ids, p):
        """Returns a list of (channel, reason) for channels whose limits the preset could not set."""
        keys = {k: v for k, v in p.items() if k in CH_SCHEMA and k != 'n'}
        lim = {k: p[k] for k in limits.KEYS if k in p}
        bad = []
        for i in ids:
            self.cfg(i, keys)
            if lim:
                ok, msg = limits.set_limits(self.ch[i], lim)
                if not ok:
                    bad.append((i, msg))
            self.set_value(i, self.ch[i]['c'] if 'c' in lim else self.ch[i]['v'], False)
        self.last = [None] * NCH
        return bad

    def preset_from(self, i):
        c = self.ch[i]
        p = {k: c[k] for k in ('m', 'mn', 'mx', 'c', 'tt', 'rv', 'tr', 'a0', 'a1', 'sa', 'ph')}
        p['f'] = self.s['freq']
        return p

    # ---- master / safety ----
    def set_master(self, on):
        self.master = bool(on)
        self.s['master'] = self.master
        if self.oe_hook:
            self.oe_hook(self.master)
        if self.drv.present:
            try:
                if not self.master:
                    self.drv.all_off()
            except OSError:
                self.drv.present = False
        self.write_all()
        self.changed = self.dirty = True

    def estop(self):
        for i in range(NCH):
            self.ch[i]['en'] = False
            self.ch[i]['sw'] = False
            self.vel[i] = 0.0
        if self.drv.present:
            try:
                self.drv.all_off()
            except OSError:
                self.drv.present = False
        self.write_all()
        self.changed = self.dirty = True

    # ---- scenes ----
    def snapshot(self, ids=None):
        ids = range(NCH) if ids is None else ids
        return {str(i): [1 if self.ch[i]['en'] else 0, self.ch[i]['v']] for i in ids}

    def apply_scene(self, sc, trans=0.0):
        for k, (en, v) in sc.items():
            i = int(k)
            if not 0 <= i < NCH:
                continue
            c = self.ch[i]
            v = self.clampv(i, v)
            if trans > 0 and c['en'] and en and c['m'] != 'dig':
                # real distance when move_by works in real us (Reverse + rveven), so every joint still arrives on time
                ev = c['rv'] and self.s.get('rveven', True)
                dist = abs(self.phys(i, v) - self.phys(i)) if ev else abs(v - self.cur[i])
                self.vel[i] = dist / trans if dist > 0 else 0.0
            else:
                self.vel[i] = 0.0
            c['v'] = v
            if en and not c['en']:
                self.cur[i] = float(c['v']) if trans <= 0 else self.cur[i]
            c['en'] = bool(en)
        self.changed = self.dirty = True

    # ---- profiles ----
    def profile_snapshot(self):
        return {'ch': [dict(c) for c in self.ch], 'drv': {k: self.s[k] for k in DRV_KEYS}}

    def apply_profile(self, p):
        self.bad = []                       # (channel, reason) whose stored limits broke the rule and were reset
        for i, src in enumerate(p.get('ch', [])[:NCH]):
            base = new_channel(src.get('m', 'servo'))
            base.update({k: v for k, v in src.items() if k in base})
            err = limits.repair(base)
            if err:
                self.bad.append((i, err))
            self.ch[i].clear()
            self.ch[i].update(base)
            self.cur[i] = float(base['v'])
            self.vel[i] = 0.0
        self.s.update(clean(p.get('drv', {}), SETTINGS_SCHEMA))
        self.recalc()
        self.changed = self.dirty = True
