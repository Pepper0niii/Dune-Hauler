# v3: PS4 controller (PadMixin). The whole path from the controller to a servo:
#   ds4.read()  ->  pad_step(): sticks / buttons -> eng.set_value()  ->  engine -> PCA9685
# ds4 is the C module in the v3 firmware (Bluepad32, Bluetooth Classic). It keeps only the LATEST report, so a slow
# loop never acts on old stick positions. Every limit, Reverse and calibration rule still applies: set_value() clips
# to min..max like a phone tap, and while a calibration runs the controller can only do E-STOP.
#
# Buttons (PS4 names; Bluepad32 reports them with Xbox names: Cross = A, Circle = B, Square = X, Triangle = Y):
#   Left stick up/down   joint 'ls' (default CH2 lift)        L2 / R2   joint 'tr' (default CH3 grip): L2 -, R2 +
#   Right stick up/down  joint 'rs' (default none)            D-pad     up/down = faster/slower (v3.4), right/left = 'tr' step
#   Cross   HOME (mapped joints)      Options  Speed <-> Position mode      L1 / R1  slower / faster
#   Share held 1 s   joints ON (+ OUTPUT on) / joints OFF     PS        E-STOP (all outputs off)
#   (v4.0: this is only the DEFAULT. pad['bm'] says which button does what - see padmap.py; the new functions
#    (four couplers, Record, Play for each recording) are in padmap.py and rec.py.)
# Speed mode: stick = speed, let go = stays.  Position mode: stick = position around neutral, let go = back to neutral.
# Safety: controller lost (Bluetooth gone, or no new report for 1 s) = E-STOP, as for a phone E-STOP.
# v3.1 PAIRING WINDOW: searching for new controllers (Bluetooth inquiry) takes the radio away from Wi-Fi - measured on
# the board: with the search always on, 2 of 47 pings and 1 of 5 page loads got through. So the search only runs in a
# window opened from the app (default 60 s), and stops early as soon as a controller connects. A controller paired
# before reconnects at any time without it (press PS): that only needs the cheap "connectable" mode.
from util import sleep_ms, ticks_ms, ticks_diff, ticks_add
import limits
from padmap import DEFAULT_BM, DEFAULT_CP, bm_ok, mask
try:
    import ds4
except ImportError:            # v2 firmware or the PC simulator without the fake module: no controller feature
    ds4 = None

STALE_MS = 1000                # no new report for this long = link lost
SHARE_HOLD_MS = 1000
REPEAT_MS = 150                # D-pad auto-repeat while held
TOP = 4                        # v3.5: speed levels 0..4 = very slow .. very fast; full-sweep times in pad 'sp' (0.1 s)
# button bits (Bluepad32 uni_gamepad.h)
B_CROSS, B_L1, B_R1 = 0x01, 0x10, 0x20
D_UP, D_DOWN, D_RIGHT, D_LEFT = 1, 2, 4, 8
M_PS, M_SHARE, M_OPTIONS = 1, 2, 4

PHONES_WITH_BT = 2             # Bluetooth takes ~30 KB of the network memory: 2 phones + the controller, not 3
# v3.2: at a limit the controller rumbles for as long as the stick (or D-pad) keeps pushing into it - a pulse of
# LIM_PULSE_MS renewed every LIM_REPEAT_MS, so it stops within a quarter second of letting go.
LIM_PULSE_MS, LIM_REPEAT_MS = 250, 200

# v3.2 'arm': joints ON by themselves when the controller first connects after power-up (no phone needed).
#      'hs':  Cross (HOME) glides to neutral; seconds a full min..max travel takes (was instant).
PAD_DEFAULT = {'on': True, 'pwin': 60, 'mode': 'spd', 'lvl': 2, 'dz': 10, 'st': 5,
               'ls': 1, 'lsi': False, 'tr': 2, 'tri': False, 'rs': -1, 'rsi': False, 'arm': True, 'hs': 3, 'sp': [80, 40, 20, 10, 5],
               'bm': DEFAULT_BM, 'cp': DEFAULT_CP}
PAD_SCHEMA = {'on': ('b',), 'pwin': ('i', 15, 300), 'mode': ('e', ('spd', 'pos')), 'lvl': ('i', 0, 4), 'l5': ('b',), 'dz': ('i', 0, 50),
              'st': ('i', 1, 100), 'ls': ('i', -1, 15), 'lsi': ('b',), 'tr': ('i', -1, 15), 'tri': ('b',),
              'rs': ('i', -1, 15), 'rsi': ('b',), 'arm': ('b',), 'hs': ('i', 1, 20), 'sp': ('l', 5, 1, 600),
              'bm': ('m',), 'cp': ('l', 4, -1, 15)}
# v3.6 light bar = speed level 0..4 (blue, cyan, green, yellow, RED = fastest); joints off dim white, E-STOP white
COLORS = {0: (0, 0, 255), 1: (0, 160, 200), 2: (0, 200, 0), 3: (255, 160, 0), 4: (255, 0, 0),
          'off': (40, 40, 40), 'cal': (130, 0, 130), 'stop': (255, 255, 255), 'err': (255, 0, 0), 'dark': (0, 0, 0)}


def pad_clean(d):
    # strict, like the limits: a value that is not exactly right is REJECTED (never clamped - channel 40 must not
    # quietly become CH16)
    out = {}
    for k, v in d.items():
        sc = PAD_SCHEMA.get(k)
        if not sc:
            continue
        if sc[0] == 'b':
            if v is True or v is False:
                out[k] = v
        elif sc[0] == 'e':
            if v in sc[1]:
                out[k] = v
        elif sc[0] == 'm':                                 # v4.0: button -> function map (padmap.bm_ok)
            if bm_ok(v):
                out[k] = dict(v)
        elif sc[0] == 'l':                                 # list of sc[1] whole numbers, each sc[2]..sc[3]
            if isinstance(v, list) and len(v) == sc[1]:
                n = [limits.to_int(x) for x in v]
                if all(x is not None and sc[2] <= x <= sc[3] for x in n):
                    out[k] = n
        else:
            n = limits.to_int(v)
            if n is not None and sc[1] <= n <= sc[2]:
                out[k] = n
    return out


class PadMixin:
    pad = None                 # pad settings (pad.json)
    pst = None                 # live controller state for the phones

    def pad_init(self):
        self.pad = dict(PAD_DEFAULT)
        self.pad['bm'], self.pad['cp'] = dict(DEFAULT_BM), list(DEFAULT_CP)
        saved = pad_clean(self.store.load('pad', {}))
        moved = 'lvl' in saved and not saved.get('l5')
        if moved:                                          # v3.5: 3 levels became 5 - same speed on the new scale
            saved['lvl'] += 1
        saved['l5'] = True
        self.pad.update(saved)
        self.store.register('pad', self.pad_save)
        if moved:
            self.save_now('pad')                           # saved at once: a second boot must not move it again
        self.pst = {'t': 'pad', 'fw': ds4 is not None, 'bt': False, 'con': False, 'name': '', 'bat': 0}
        self.pk = {'pend': None, 'seq': -1, 'tseq': 0, 'b': 0, 'd': 0, 'm': 0, 'tsh': 0, 'trep': 0, 'rep': 400, 'col': None, 'lost': False,
                   'stopped': False, 'held': {}, 'lim': {}, 'tb': 0, 'home': {}, 'first': True,
                   'cw': [False] * 4, 'cs': [False] * 4}         # v4.1 couplers: button wants a press / press applied
        self.rec_init()                                    # v4.0: the recordings on flash (rec.py)

    # ---------- the loop: 50 reads a second while a controller is connected, 5 while not ----------
    async def pad_loop(self):
        if ds4 is None:
            return
        ds4.pairing(False)                                 # no search for new controllers unless the app asks
        ds4.start()
        self.srv.max_cl = min(self.srv.max_cl, PHONES_WITH_BT)
        t = ticks_ms()
        while True:
            await sleep_ms(20 if self.pst['con'] else 200)
            now = ticks_ms()
            dt = min(ticks_diff(now, t), 100) / 1000.0
            t = now
            try:
                self.pad_step(ds4.read(), now, dt)
            except Exception as e:
                print('pad:', repr(e))

    def pad_step(self, r, now, dt):
        k, st = self.pk, self.pst
        k['now'] = now
        self.rec_step(now, dt)                             # v4.0: record / play (rec.py), also notices a lost controller
        if k['pend'] is not None and ticks_diff(now, k['pend']) >= 0:
            self.pad_pair(False, 'pairing window closed (time up)')
        if r is None or not self.pad['on']:               # no controller (or switched off in the app)
            if st['con']:
                self.pad_lost('controller disconnected' if r is None else 'controller switched off in the app')
                st['con'] = False
                self.bc(st)
            return
        seq = r[0]
        if not st['con']:                                  # (re)connected: outputs are NOT switched on by this
            st['con'], k['lost'], k['seq'], k['tseq'] = True, False, seq, now
            k['b'], k['d'], k['m'] = r[1], r[2], r[3]      # buttons already down when connecting do nothing
            k['col'], k['held'] = None, {}
            st['name'] = ds4.info()[3] if ds4 else ''
            if k['pend'] is not None:
                self.pad_pair(False, 'pairing window closed: a controller connected')
            self.log('PS4 controller connected%s' % (' (%s)' % st['name'] if st['name'] else ''))
            self.toast(None, 'PS4 controller connected')
            self.pad_rumble(150, 90)
            # v3.2: the first connection after power-up switches the joints ON (team: boot profile + controller =
            # ready to go, no phone). After an E-STOP or a lost controller it is SHARE 1 s again, as before.
            if k['first']:
                k['first'] = False
                if self.pad['arm'] and not k['stopped'] and not self.cal:
                    self.pad_arm(True)
            self.bc(st)
            return
        if seq != k['seq']:
            k['seq'], k['tseq'] = seq, now
            self.last_client = now                         # a live controller counts as a phone for the failsafe
            if k['lost']:                                  # signal back after a gap: outputs stay OFF (Share 1 s)
                k['lost'] = False
                k['b'], k['d'], k['m'] = r[1], r[2], r[3]
                self.log('PS4 controller signal back')
                self.bc(st)
                return
        elif ticks_diff(now, k['tseq']) > STALE_MS:
            if not k['lost']:
                self.pad_lost('no signal from the controller for 1 s')
            return
        if k['lost']:
            return
        b, d, m = r[1], r[2], r[3]
        pb, pdd, pm = k['b'], k['d'], k['m']
        k['b'], k['d'], k['m'] = b, d, m
        cur, prv = mask(b, d, m), mask(pb, pdd, pm)
        ed, hd = self.pad_fns(cur, prv)                    # v4.0: the functions whose button was pressed / is down
        if r[10] and r[10] != st['bat'] and abs(r[10] - st['bat']) > 8:
            st['bat'] = r[10]
            self.bc(st)
        if 'estop' in ed:                                  # E-STOP works always, also during a calibration
            k['stopped'], k['home'] = True, {}
            self.rec_stop('E-STOP')
            self.do_estop('PS4 controller')
            self.cp_rest()                                 # v4.1: no coupler comes back pressed after SHARE
            self.pad_rumble(400, 255)
            self.pad_color()
            return
        if self.cal:                                       # calibration owns the joint: the controller only watches
            k['home'] = {}
            self.pad_couplers((), ())                      # v4.1: a held coupler is released (only if one was pressed)
            self.pad_color()
            return
        p = self.pad
        if 'joints' in hd:
            if 'joints' in ed:
                k['tsh'] = now
            elif k['tsh'] and ticks_diff(now, k['tsh']) >= SHARE_HOLD_MS:
                k['tsh'] = 0
                self.pad_arm()
        else:
            k['tsh'] = 0
        if 'mode' in ed:
            self.pad_set({'mode': 'pos' if p['mode'] == 'spd' else 'spd'})
            self.pad_rumble(60, 90)
        # speed level: L1 / R1, and v3.4 D-pad down / up (team). One press = one level; at the end a longer buzz.
        if 'slower' in ed:
            self.pad_level(-1)
        if 'faster' in ed:
            self.pad_level(1)
        for f in ed:                                       # v4.0: Record, Play (padmap.py / rec.py)
            self.pad_do(f, now)
        self.pad_couplers(ed, hd)                          # v4.1: couplers pressed while held (padmap.py)
        moved = False
        home = k['home']
        if self.rr['m'] in ('ease', 'play'):               # a recording is playing: it owns the arm joints
            self.pad_color()
            return
        if 'home' in ed:                                   # HOME: glide to neutral at the 'hs' speed (see pad_home)
            for i in (p['ls'], p['tr'], p['rs']):
                if self.pad_ok(i):
                    home[i] = True
            k['held'] = {}
        g, pg = self.pad_gb(cur), self.pad_gb(prv)
        if g and (g != pg or ticks_diff(now, k['trep']) >= k['rep']):      # grip step: one per press, repeats while held
            k['trep'], k['rep'] = now, (400 if g != pg else REPEAT_MS)        # first repeat a bit later
            for bit, key, sgn in ((1, 'tr', 1), (2, 'tr', -1)):
                i = p[key]
                if g & bit and self.pad_ok(i):
                    home.pop(i, None)                      # touching a joint takes it back from HOME
                    moved |= self.pad_move(i, self.eng.move_by(i, self.ch[i]['v'], sgn * p['st']))
        dz = p['dz'] / 100.0
        for key, raw in (('ls', -r[5] / 512.0), ('rs', -r[7] / 512.0), ('tr', (r[9] - r[8]) / 1023.0)):
            i = p[key]
            if i < 0:
                continue
            v = -raw if p[key + 'i'] else raw
            v = 0.0 if abs(v) < dz else (v - dz if v > 0 else v + dz) / (1.0 - dz)    # dead zone, then 0..1 again
            if v != 0.0:
                home.pop(i, None)
            if self.pad_ok(i) and i not in home:
                moved |= self.pad_axis(i, max(-1.0, min(1.0, v)), dt)
        for i in list(home):
            moved |= self.pad_home(i, dt)
        if moved:
            self.last_act = now
            self.hub.emit('val')
        self.pad_color()

    def pad_level(self, step):
        lv = self.pad['lvl'] + step
        if 0 <= lv <= TOP:
            self.pad_set({'lvl': lv})
            self.pad_rumble(50, 70)
        else:
            self.pad_rumble(250, 120)                      # already slowest / fastest

    def pad_ok(self, i):
        return 0 <= i < len(self.ch) and self.ch[i]['en'] and self.eng.master and self.ch[i]['m'] != 'dig'

    def pad_axis(self, i, v, dt):
        c, held = self.ch[i], self.pk['held']
        rate = (c['mx'] - c['mn']) * 10 / self.pad['sp'][self.pad['lvl']] * dt   # us this step at full deflection
        if self.pad['mode'] == 'spd':
            return v != 0.0 and self.pad_move(i, self.eng.move_by(i, c['v'], v * rate))
        if v != 0.0:                                       # position: stick = place between neutral and an end
            held[i] = True
            tgt = c['c'] + v * ((c['mx'] - c['c']) if v > 0 else (c['c'] - c['mn']))
        elif held.get(i):                                  # let go: glide back to neutral, then let the joint be
            tgt = c['c']
        else:
            return False
        cur = c['v']
        nv = self.pad_toward(i, cur, tgt, rate * 2)
        if nv == c['c'] and v == 0.0:
            held.pop(i, None)
        if nv == cur:                                      # holding the stick at an end: keep rumbling
            if v != 0.0 and (cur >= c['mx'] or cur <= c['mn']):
                self.pad_buzz(i, 'mx' if cur >= c['mx'] else 'mn')
            return False
        return self.pad_move(i, nv)

    def pad_move(self, i, v):
        # one move asked by a stick / D-pad. Pushing INTO a limit (also when already there) rumbles - see pad_buzz.
        c = self.ch[i]
        at = 'mx' if v >= c['mx'] else 'mn' if v <= c['mn'] else ''
        if at:
            self.pad_buzz(i, at)
        else:
            self.pk['lim'].pop(i, None)
        old = c['v']
        if at and old == c[at]:                            # already there: nothing to move (and nothing to save)
            return False
        self.eng.set_value(i, v)
        return c['v'] != old

    def pad_buzz(self, i, at):
        k = self.pk
        now = k.get('now') or ticks_ms()
        if k['lim'].get(i) != at or ticks_diff(now, k['tb']) >= LIM_REPEAT_MS:
            k['lim'][i], k['tb'] = at, now
            self.pad_rumble(LIM_PULSE_MS, 140)

    def pad_home(self, i, dt):
        # Cross: the joint glides to neutral; a full min..max travel takes 'hs' seconds
        c, home = self.ch[i], self.pk['home']
        if not self.pad_ok(i):
            home.pop(i, None)
            return False
        cur, tgt = c['v'], c['c']
        nv = self.pad_toward(i, cur, tgt, (c['mx'] - c['mn']) / self.pad['hs'] * dt)
        if nv == tgt:
            home.pop(i, None)
        if nv == cur:
            return False
        self.eng.set_value(i, nv)
        return True

    def pad_toward(self, i, cur, tgt, st):
        # one step of st REAL us from cur toward tgt (values), never past it (see engine.move_by)
        if tgt == cur:
            return cur
        nv = self.eng.move_by(i, cur, st if tgt > cur else -st)
        return min(nv, tgt) if tgt > cur else max(nv, tgt)

    def pad_arm(self, force_on=False):
        p, ids = self.pad, []
        for i in (p['ls'], p['tr'], p['rs']) + tuple(p['cp']):   # v4.0: the four couplers come on with the joints
            if 0 <= i < len(self.ch) and i not in ids:
                ids.append(i)
        if not ids:
            return
        if force_on and self.eng.master and all(self.ch[i]['en'] for i in ids):
            return                                         # already on
        if not force_on and self.eng.master and all(self.ch[i]['en'] for i in ids):
            self.eng.set_en(ids, False)
            self.log('PS4 controller: joints OFF')
            self.pad_rumble(120, 100)
        else:
            if not self.eng.master:
                self.eng.set_master(True)
                self.hub.emit('master')
            self.cp_rest()                                 # v4.1: couplers start released
            self.eng.set_en(ids, True)
            self.pk['stopped'] = False
            self.log('PS4 controller: joints ON')
            self.pad_rumble(250, 160)
        self.hub.emit('ens')

    def pad_lost(self, why):
        k, st = self.pk, self.pst
        self.rec_stop(why)                                 # v4.0: a recording / playback ends with the controller
        k['lost'], k['held'], k['home'] = True, {}, {}
        self.cp_rest()                                     # v4.1: a lost controller releases every coupler
        if not ds4 or ds4.read() is None:
            st['con'] = False
        if any(c['en'] for c in self.ch):                  # team's rule: lost controller = all outputs off
            self.do_estop(why)
        else:
            self.log(why)
        self.toast(None, 'PS4 controller lost: %s' % why, 'warn')
        self.bc(st)

    def pad_color(self):
        k = self.pk
        if not self.drv.present or self.safe:              # v3.7: something wrong (no PCA9685 / safe mode): blink red
            want = 'err' if (k.get('now') or 0) // 300 % 2 else 'dark'
        elif k['stopped']:
            want = 'stop'
        elif self.cal:
            want = 'cal'
        elif not (self.eng.master and any(self.ch[i]['en'] for i in (self.pad['ls'], self.pad['tr'], self.pad['rs'])
                                          if 0 <= i < len(self.ch))):
            want = 'off'
        else:
            want = self.pad['lvl']
        if want != k['col'] and ds4:
            k['col'] = want
            ds4.color(*COLORS[want])

    def pad_rumble(self, ms, strength):
        if ds4 and self.pst['con']:
            ds4.rumble(ms, strength)

    def pad_pair(self, on, why=''):
        # open / close the window in which a NEW controller may pair (see the top of this file)
        k = self.pk
        if on:
            k['pend'] = ticks_add(k.get('now') or ticks_ms(), self.pad['pwin'] * 1000)
            self.log('PS4 pairing window open for %d s' % self.pad['pwin'])
        else:
            if k['pend'] is None:
                return
            k['pend'] = None
            self.log('PS4 ' + (why or 'pairing window closed'))
        if ds4:
            ds4.pairing(on)
        self.bc(self.pad_msg())

    def pad_set(self, d):
        d = pad_clean(d)
        if not d:
            return
        cp = [x for x in d.get('cp', ()) if x >= 0]
        if len(cp) != len(set(cp)):
            return self.toast(None, 'Each coupler needs its own channel', 'err')
        self.pad.update(d)
        self.pk['held'] = {}
        self.save_now('pad')
        self.bc(self.pad_msg())
        if 'bm' in d or 'cp' in d:
            self.bcl(self.padfn_msg)

    def pad_save(self):
        # v4.0: the button map and the coupler channels are only written when they differ from the defaults, so the
        # file stays as small as before (the check 'pad.json < 300 bytes') until someone really changes them
        d = dict(self.pad)
        if d['bm'] == DEFAULT_BM:
            del d['bm']
        if d['cp'] == DEFAULT_CP:
            del d['cp']
        return d

    def pad_msg(self):
        m = dict(self.pst)
        m['p'] = {k: v for k, v in self.pad.items() if k != 'bm' and k != 'cp'}   # those two travel in padfn_msg
        k = self.pk                                        # seconds left in the pairing window (0 = closed)
        m['pair'] = 0 if k['pend'] is None else max(1, ticks_diff(k['pend'], k.get('now') or ticks_ms()) // 1000)
        return m

    # ---------- phone messages ----------
    def m_pad_q(self, cl, m):
        cl.send(self.pad_msg())
        cl.later(self.padfn_msg)                           # v4.0: the functions / buttons to choose from, the recordings
        cl.later(self.rec_msg)                             # (built when their turn comes: the phone's queue holds 8192 bytes)

    def m_pad_cfg(self, cl, m):
        d = m.get('d')
        if isinstance(d, dict):
            self.pad_set(d)

    def m_pad_pair(self, cl, m):
        self.pad_pair(m.get('on') is True)

    def m_pad_forget(self, cl, m):
        if ds4:
            ds4.forget()
            self.log('PS4 controller: all paired controllers forgotten')
            self.toast(None, 'Paired controllers forgotten. Pair again: hold SHARE + PS until the light flashes.')
