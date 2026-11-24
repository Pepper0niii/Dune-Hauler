# v3.8: which pad button does what (button assignment) and the four servo couplers.
# bm = {button: function}. A button has ONE function; a function may sit on several buttons (today's defaults:
# Slower on L1 and D-pad down, Faster on R1 and D-pad up). Saved in pad.json. E-STOP must always stay on a button.
# Raw report -> one 15-bit mask (see mask()), so every button is looked at the same way.
BT = ('cross', 'circle', 'square', 'triangle', 'l1', 'r1', 'l3', 'r3', 'up', 'down', 'right', 'left', 'ps', 'share', 'options')
BN = ('Cross', 'Circle', 'Square', 'Triangle', 'L1', 'R1', 'L3', 'R3', 'D-pad up', 'D-pad down', 'D-pad right',
      'D-pad left', 'PS', 'SHARE', 'OPTIONS')
BIT = {n: 1 << i for i, n in enumerate(BT)}
# functions in the order the page lists them; 'p<N>' (play recording N) are added by rec.py
FN = (('estop', 'E-STOP'), ('joints', 'Joints on / off (hold 1 s)'), ('home', 'HOME'), ('mode', 'Speed / Position'),
      ('slower', 'Slower'), ('faster', 'Faster'), ('gm', 'Grip step -'), ('gp', 'Grip step +'),
      ('cr', 'Right coupler'), ('cl', 'Left coupler'), ('cf', 'Front coupler'), ('cb', 'Back coupler'), ('rec', 'Record'))
NAMES = dict(FN)
# today's mapping, and the new functions on the buttons nothing else uses (Circle, Square, Triangle, L3, R3)
DEFAULT_BM = {'ps': 'estop', 'share': 'joints', 'cross': 'home', 'options': 'mode', 'l1': 'slower', 'down': 'slower',
              'r1': 'faster', 'up': 'faster', 'left': 'gm', 'right': 'gp', 'circle': 'cr', 'square': 'cl',
              'triangle': 'cf', 'l3': 'cb', 'r3': 'rec'}
DEFAULT_CP = [3, 4, 5, 6]           # right, left, front, back: the first four channels after the clamp's lift CH2 / grip CH3
COUP = ('cr', 'cl', 'cf', 'cb')


def mask(b, d, m):
    # Bluepad32 buttons (A B X Y L1 R1 .. L3 R3), D-pad bits, misc bits -> bit i = BT[i]
    return (b & 0x3F) | ((b >> 2) & 0xC0) | ((d & 15) << 8) | ((m & 7) << 12)


def valid_fn(f):
    return isinstance(f, str) and (f in NAMES or (1 < len(f) <= 4 and f[0] == 'p' and f[1:].isdigit()))


def bm_ok(d):
    # strict like the other pad settings: all of it or nothing; E-STOP must be on some button
    return (isinstance(d, dict) and all(k in BIT and valid_fn(f) for k, f in d.items())
            and 'estop' in list(d.values()))


class PadMapMixin:
    def pad_fns(self, cur, prv):
        # functions whose button was just pressed (ed) and whose button is down (hd)
        ed, hd = set(), set()
        for n, f in self.pad['bm'].items():
            bit = BIT[n]
            if cur & bit:
                hd.add(f)
                if not prv & bit:
                    ed.add(f)
        return ed, hd

    def pad_gb(self, mk):
        g = 0
        for n, f in self.pad['bm'].items():
            if mk & BIT[n]:
                g |= 1 if f == 'gp' else 2 if f == 'gm' else 0
        return g

    def fn_name(self, f):
        if f in NAMES:
            return NAMES[f]
        r = self.recs.get(int(f[1:])) if f[0] == 'p' and f[1:].isdigit() else None
        return 'Play ' + (r[0] if r else f)

    # ---------- assignment ----------
    def pad_assign(self, btn, fn):
        # fn '' = no function. Returns (ok, message). One function per button: the old one is freed (and the message
        # says so). E-STOP can never be left without a button.
        if btn not in BIT:
            return False, 'Unknown button'
        bm = dict(self.pad['bm'])
        old = bm.get(btn)
        if fn and not valid_fn(fn):
            return False, 'Unknown function'
        if fn[:1] == 'p' and fn not in NAMES and int(fn[1:]) not in self.recs:
            return False, 'That recording does not exist'
        if old == fn or (not old and not fn):
            return True, ''
        if old == 'estop' and list(bm.values()).count('estop') == 1:
            return False, 'E-STOP must stay on a button: give it another button first'
        if fn:
            bm[btn] = fn
        else:
            del bm[btn]
        self.pad['bm'] = bm
        self.save_now('pad')
        i = BT.index(btn)
        msg = '%s: %s' % (BN[i], self.fn_name(fn) if fn else 'nothing')
        if old:
            msg += '. %s freed from %s' % (self.fn_name(old), BN[i])
            if old not in list(bm.values()):
                msg += ' (now on no button)'
        return True, msg

    def pad_btn_reset(self):
        self.pad['bm'] = dict(DEFAULT_BM)            # recordings start unassigned again
        self.save_now('pad')

    # ---------- couplers: a button moves its servo to the other end (min <-> max from the calibration) ----------
    def pad_coupler(self, n):
        i = self.pad['cp'][n]
        if i < 0 or not self.pad_ok(i):
            self.pad_rumble(150, 90)                 # not set, or joints off / E-STOP
            return
        c = self.ch[i]
        self.eng.set_value(i, c['mn'] if c['v'] > (c['mn'] + c['mx']) / 2.0 else c['mx'], False)   # only this channel
        self.hub.emit('val')
        self.pad_rumble(60, 120)

    def pad_do(self, f, now):
        # the functions added in 3.8 (the older ones are in pad.pad_step)
        if f == 'rec':
            self.rec_toggle(now)
        elif f in COUP:
            self.pad_coupler(COUP.index(f))
        elif f[0] == 'p' and f[1:].isdigit():
            self.rec_play(int(f[1:]), now)

    # ---------- phone messages ----------
    def padfn_msg(self):
        f = [list(x) for x in FN]
        for n in sorted(self.recs):
            f.append(['p%d' % n, 'Play ' + self.recs[n][0]])
        return {'t': 'padfn', 'f': f, 'b': [[BT[i], BN[i]] for i in range(len(BT))], 'bm': self.pad['bm'], 'cp': self.pad['cp']}

    def m_pad_btn(self, cl, m):
        b, f = m.get('b'), m.get('f', '')
        ok, msg = self.pad_assign(b, f) if isinstance(b, str) and isinstance(f, str) else (False, 'Bad request')
        if msg:
            self.toast(cl if not ok else None, msg, 'ok' if ok else 'err')
        self.bcl(self.padfn_msg)

    def m_pad_btnreset(self, cl, m):
        self.pad_btn_reset()
        self.toast(None, 'Buttons back to the defaults')
        self.bcl(self.padfn_msg)
