# v4.0: which pad button does what (button assignment) and the four servo couplers.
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
COUP_PAIRS = ((0, 1), (2, 3))       # v4.1: right / left and front / back are never pressed together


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

    # ---------- couplers (v4.1): HOLD to press. Button down = the max end (pressed), let go = the min end (rest). ----------
    # For optocouplers use the channel mode Digital ("Relay / on-off switch"): max = output fully on, min = fully off.
    # A press only counts if it STARTED as a press (a button already down at connect / arm / E-STOP does nothing).
    # Right + left, or front + back, held together = both released (the car never gets two opposite buttons).
    def cp_ok(self, i):
        # like pad_ok, but Digital channels are allowed (pad_ok keeps them away from the sticks)
        return 0 <= i < len(self.ch) and self.ch[i]['en'] and self.eng.master

    def cp_rest(self):
        # every coupler back to its rest end, no press remembered (E-STOP, lost controller, calibration, joints ON)
        self.pk['cw'], self.pk['cs'] = [False] * 4, [False] * 4
        moved = False
        for i in self.pad['cp']:
            if 0 <= i < len(self.ch):
                c = self.ch[i]
                if c['v'] != c['mn']:
                    self.eng.set_value(i, c['mn'], False)
                    moved = True
        if moved:
            self.hub.emit('val')

    def pad_couplers(self, ed, hd):
        cw = self.pk['cw']
        for n in range(4):
            f, i = COUP[n], self.pad['cp'][n]
            if f in ed:
                if i < 0 or not self.cp_ok(i):
                    self.pad_rumble(150, 90)         # not set, channel off, or joints off / E-STOP
                    cw[n] = False
                    continue
                cw[n] = True
            elif f not in hd:
                cw[n] = False
        want = list(cw)
        for p, q in COUP_PAIRS:
            if want[p] and want[q]:
                want[p] = want[q] = False
        moved = False
        for n in range(4):
            i = self.pad['cp'][n]
            if i < 0 or not self.cp_ok(i):
                continue
            c = self.ch[i]
            t = c['mx'] if want[n] else c['mn']
            if want[n] != self.pk['cs'][n]:          # write only on a change: the phone may still move the channel
                self.pk['cs'][n] = want[n]
                if c['v'] != t:
                    self.eng.set_value(i, t, False)  # only this channel, never its sync-group mates
                    moved = True
        if moved:
            self.hub.emit('val')

    def pad_do(self, f, now):
        # the functions added in 4.0 (the older ones are in pad.pad_step; the couplers in pad_couplers)
        if f == 'rec':
            self.rec_toggle(now)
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
