# Guided calibration (CalibMixin), buttons only:
#   cal_start -> the joint goes SLOWLY to its neutral (the saved home 'c') -> MAX side: cal_nudge +1/+5 us until it
#   looks right -> cal_mark ("This is the MAX": saved 5 us back toward neutral) -> back to neutral -> MIN side the same
#   way -> back to neutral -> cal_save (saves min and max; v3.2: plus the neutral/home if "Set HOME here" was tapped).
# Cancel, E-STOP, joint OFF, OUTPUT off or the phone leaving restore the old limits. While calibrating, ONLY in memory,
# the channel's mn..mx is widened to fmn..fmx (pulses stay clipped to it); flash keeps the old limits (the 'channels'
# save source is swapped). The confirmed set is saved via change_limits() -> limits.set_limits (all-or-nothing).
# UNLOCK (cal_unlock, confirmed twice on the page): the working window becomes the whole servo range of the mode
# (500..2500 us) instead of the factory limits. An end marked while unlocked becomes the new FACTORY limit at the
# exact spot you stopped, and the working min / max 5 us inside it. Cancel restores everything, as always.
# REVERSE (cal_rev): flips the joint's direction (the channel's 'rv', mirrored around neutral) without moving it, so
# +1 / MAX go the way the mechanism should. Marks are kept as REAL pulse numbers (k['lo'] / k['hi'] = the min / max
# that will be saved), so a Reverse tap never mixes them up. Saved together with the limits; Cancel restores it.
from util import asyncio, sleep_ms, ticks_ms, ticks_diff
import limits

MOVE_US_S = 80          # speed of every automatic move (to neutral), servo mode (us per second)
BACKOFF_US = 5          # a marked limit is saved this much back toward neutral
NUDGE_MAX = 5           # largest single nudge (us)
HOLD_MS = 1000          # dead-man: while the joint moves by itself the page sends cal_hold every 300 ms
IDLE_MS = 120000        # no calibration message for this long -> cancel
STEP_MS = 50


class CalibMixin:
    cal = None

    def cal_msg(self, e=''):
        k = self.cal
        if not k:
            return {'t': 'cal', 'phase': 'idle', 'e': e}
        return {'t': 'cal', 'i': k['i'], 'phase': 'move' if k['mv'] else k['side'], 'side': k['side'],
                'lo': k['lo'], 'hi': k['hi'], 'v': round(self.eng.cur[k['i']]), 'fmn': k['old']['fmn'],
                'fmx': k['old']['fmx'], 'old': k['old'], 'home': k['home'], 'bk': BACKOFF_US, 'e': e,
                'unl': k['unl'], 'wmn': k['wmn'], 'wmx': k['wmx'], 'flo': k['flo'], 'fhi': k['fhi'],
                'rv': bool(self.ch[k['i']]['rv']), 'rv0': k['rv0']}

    def cal_slot(self, side):
        # which saved limit a side fills: MAX is the real max unless the joint is reversed
        return 'hi' if (side == 'max') != bool(self.ch[self.cal['i']]['rv']) else 'lo'

    def cal_next(self):
        k = self.cal
        if k['hi'] is not None and k['lo'] is not None:
            return 'save'
        s = k['side'] if k['side'] in ('max', 'min') else 'max'
        if k[self.cal_slot(s)] is not None:
            s = 'min' if s == 'max' else 'max'
        return s

    def cal_bc(self, e=''):
        self.bc(self.cal_msg(e))

    def cal_src(self):
        # what gets saved as 'channels' while calibrating: the calibrating channel with its previous limits
        k = self.cal
        if not k:
            return self.ch
        out = list(self.ch)
        c = dict(self.ch[k['i']])
        c.update(k['old'])
        c['rv'] = k['rv0']
        c['v'] = min(max(c['v'], c['mn']), c['mx'])
        out[k['i']] = c
        return out

    def cal_refuse(self, cl, msg):
        self.toast(cl, msg, 'err')
        cl.send(self.cal_msg(msg))

    def m_cal_start(self, cl, m):
        i = limits.to_int(m.get('i'))
        if self.cal:
            return self.cal_refuse(cl, 'A calibration is already running (CH%d)' % (self.cal['i'] + 1))
        if i is None or not 0 <= i < len(self.ch):
            return self.cal_refuse(cl, 'Unknown channel')
        c = self.ch[i]
        why = ('PCA9685 driver not found' if not self.drv.present else 'OUTPUT is off' if not self.eng.master
               else 'Switch the joint ON first' if not c['en'] else 'Digital channels cannot be calibrated'
               if c['m'] == 'dig' else '')
        if why:
            return self.cal_refuse(cl, 'Cannot calibrate: ' + why)
        old = limits.current(c)
        sp = MOVE_US_S if c['m'] == 'servo' else max(1.0, (old['fmx'] - old['fmn']) / 25.0)
        now = ticks_ms()
        self.cal = {'i': i, 'old': old, 'home': old['c'], 'side': 'max', 'mv': True, 'lo': None, 'hi': None,
                    'unl': False, 'flo': None, 'fhi': None, 'rv0': bool(c['rv']),
                    'cl': cl, 'sp': sp, 'th': now, 'ta': now, 'wmn': old['fmn'], 'wmx': old['fmx']}
        self.cal_gsrc = self.store.src.get('channels')
        self.store.register('channels', self.cal_src)
        self.eng.keep_still(i, lambda: c.update(mn=old['fmn'], mx=old['fmx']))   # window = factory limits, memory only
        self.log('CH%d calibration started (neutral %d, factory %d..%d)' % (i + 1, old['c'], old['fmn'], old['fmx']))
        self.hub.emit('ch', [i])
        self.cal_bc()
        asyncio.create_task(self.cal_run())

    def cal_touch(self, cl):
        k = self.cal
        if k:
            k['cl'] = cl
            k['th'] = k['ta'] = ticks_ms()
        return k

    def m_cal_hold(self, cl, m):
        self.cal_touch(cl)

    def m_cal_q(self, cl, m):            # a page asks what is going on (after it connects)
        cl.send(self.cal_msg())

    def m_cal_nudge(self, cl, m):
        k = self.cal_touch(cl)
        if not k:
            return
        d = m.get('d')
        d = limits.to_int(d) if not isinstance(d, str) else None
        if d is None or d == 0 or not -NUDGE_MAX <= d <= NUDGE_MAX:
            return self.cal_refuse(cl, 'A nudge must be a whole number from -5 to 5 (not 0)')
        if k['mv']:
            return self.cal_refuse(cl, 'Wait until the joint is at neutral (or tap STOP first)')
        i = k['i']
        v = int(round(self.ch[i]['v'])) + d
        v = min(max(v, k['wmn']), k['wmx'])      # never past the factory limits (or the servo range when unlocked)
        self.eng.set_value(i, v, False)
        self.hub.emit('val')
        # the phone sees the position in the 'live' stream; a status message only when there is something to say
        # (one ~300-byte status per nudge filled a phone's send queue when the button was held - it was dropped)
        if v in (k['wmn'], k['wmx']):
            self.cal_bc('End of the servo range' if k['unl'] else 'Factory limit reached - unlock it to go further')

    def m_cal_unlock(self, cl, m):
        k = self.cal_touch(cl)
        if not k or k['unl']:
            return
        if m.get('ok') is not True:
            return self.cal_refuse(cl, 'Unlocking needs the confirmation on the page')
        i = k['i']
        c = self.ch[i]
        lo, hi = limits.MODE_RANGE[c['m']]
        k['unl'], k['wmn'], k['wmx'] = True, lo, hi
        self.eng.keep_still(i, lambda: c.update(mn=lo, mx=hi))      # memory only, like the factory window (see top)
        self.log('CH%d calibration: factory limits UNLOCKED (window %d..%d)' % (i + 1, lo, hi))
        self.hub.emit('ch', [i])
        self.cal_bc('Factory limits unlocked: %d..%d. The ends you mark become the new factory limits.' % (lo, hi))

    def m_cal_rev(self, cl, m):          # Reverse ON / OFF: the joint does not move, only the direction flips
        k = self.cal_touch(cl)
        if not k:
            return
        i = k['i']
        c = self.ch[i]
        self.eng.keep_still(i, lambda: c.update(rv=not c['rv']))
        if k['side'] in ('max', 'min'):
            k['side'] = self.cal_next()
        self.log('CH%d calibration: direction %s' % (i + 1, 'REVERSED' if c['rv'] else 'normal'))
        self.hub.emit('ch', [i])
        self.hub.emit('val')
        self.cal_bc('Direction %s: +1 / MAX now go the other way. Saved with the limits.' %
                    ('reversed' if c['rv'] else 'normal'))

    def m_cal_stop(self, cl, m):
        k = self.cal_touch(cl)
        if k:
            k['mv'] = False
            self.eng.set_value(k['i'], self.eng.cur[k['i']], False)    # hold where it is now
            self.hub.emit('val')
            self.cal_bc()

    def m_cal_home(self, cl, m):         # go (back) to neutral, slowly
        k = self.cal_touch(cl)
        if k:
            k['mv'] = True
            self.cal_bc()

    def m_cal_sethome(self, cl, m):
        # v3.2 "Set HOME here": the joint's real pulse right now becomes its neutral (home). Saved together with min
        # and max (also into the loaded profile); Cancel puts the old home back. The joint does not move: with
        # Reverse on, the mirror point moves with the home, so the change goes through keep_still.
        k = self.cal_touch(cl)
        if not k:
            return
        if k['mv']:
            return self.cal_refuse(cl, 'Wait until the joint stops (or tap STOP first)')
        i = k['i']
        c = self.ch[i]
        real = int(round(self.eng.phys(i, c['v'])))
        lo = k['lo'] if k['lo'] is not None else k['old']['mn']
        hi = k['hi'] if k['hi'] is not None else k['old']['mx']
        if not lo < real < hi:
            return self.cal_refuse(cl, 'HOME %d must be between the min %d and the max %d - redo that end first, '
                                       'or move the joint inside' % (real, lo, hi))
        if not k['wmn'] < real < k['wmx']:
            return self.cal_refuse(cl, 'HOME must be inside the factory limits')
        self.eng.keep_still(i, lambda: c.update(c=real))
        k['home'] = real
        self.log('CH%d calibration: new HOME %d (saved with min and max)' % (i + 1, real))
        self.hub.emit('ch', [i])
        self.hub.emit('val')
        self.cal_bc('HOME set to %d us. It is saved when you tap Save (Cancel keeps the old %d).' % (real, k['old']['c']))

    def m_cal_side(self, cl, m):         # redo one side: forget its mark and start that side again from neutral
        k = self.cal_touch(cl)
        s = m.get('s')
        if k and s in ('max', 'min'):
            k['side'] = s
            sl = self.cal_slot(s)
            k[sl] = None
            k['f' + sl] = None
            k['mv'] = True
            self.cal_bc()

    def m_cal_mark(self, cl, m):
        k = self.cal_touch(cl)
        if not k:
            return
        if k['mv'] or k['side'] not in ('max', 'min'):
            return self.cal_refuse(cl, 'Nudge the joint to the end first, then tap the button')
        i, h, side = k['i'], k['home'], k['side']
        pos = int(round(self.ch[i]['v']))
        if (pos <= h) if side == 'max' else (pos >= h):
            return self.cal_refuse(cl, 'A %s must be past neutral (%d): nudge further with %s' %
                                   (side.upper(), h, '+1 / +5' if side == 'max' else '-1 / -5'))
        real = int(round(self.eng.phys(i, pos)))         # the real pulse there (differs from pos when reversed)
        sl = self.cal_slot(side)
        lim = real - BACKOFF_US if sl == 'hi' else real + BACKOFF_US
        if (lim <= h) if sl == 'hi' else (lim >= h):
            return self.cal_refuse(cl, 'Too close to neutral (%d): nudge further' % h)
        k[sl], k['f' + sl] = lim, (real if k['unl'] else None)
        k['side'] = self.cal_next()
        what = '%s end saved as %d us (%d us back from where you stopped)' % (side.upper(), lim, BACKOFF_US)
        if k['unl']:
            what += '; new factory %s %d' % ('max' if sl == 'hi' else 'min', real)
        self.log('CH%d calibration: %s' % (k['i'] + 1, what))
        k['mv'] = True                                    # back to neutral, slowly
        self.cal_bc(what)

    def m_cal_save(self, cl, m):
        k = self.cal_touch(cl)
        if not k:
            return
        i, home = k['i'], k['home']
        if (k['lo'] is None or k['hi'] is None) and home == k['old']['c']:
            return self.cal_refuse(cl, 'Set both the MAX and the MIN before saving')
        # an end that was not marked again keeps its old value (v3.2: so a new HOME alone can be saved)
        final = {'mn': k['old']['mn'] if k['lo'] is None else k['lo'],
                 'mx': k['old']['mx'] if k['hi'] is None else k['hi']}
        if home != k['old']['c']:
            final['c'] = home
        if k['flo'] is not None:                         # ends marked while unlocked: new factory limits
            final['fmn'] = k['flo']
        if k['fhi'] is not None:
            final['fmx'] = k['fhi']
        self.cal_end(None)                               # snapshot back in memory, normal saving restored
        ok, e = self.change_limits(i, final, 'fmn' in final or 'fmx' in final)
        if ok:
            pn = self.cal_to_profile(i)
            self.log('CH%d calibrated: min %d, max %d (neutral %d)%s%s' % (i + 1, final['mn'], final['mx'], home,
                     ', reversed' if self.ch[i]['rv'] else '',
                     ', factory %s..%s' % (final.get('fmn', '='), final.get('fmx', '=')) if 'fmn' in final or 'fmx' in final else ''))
            self.toast(None, 'CH%d calibrated and saved: min %d, max %d, neutral %d%s' % (
                i + 1, final['mn'], final['mx'], home, ' (profile "%s" updated too)' % pn if pn else ''))
        else:
            c = self.ch[i]
            self.eng.keep_still(i, lambda: c.update(rv=k['rv0']))
            self.toast(None, 'Calibration NOT saved (%s) - previous limits kept' % e, 'err')
        self.eng.set_value(i, home, False)              # back to neutral
        self.hub.emit('val')
        r = self.cal_msg(e)
        r.update(i=i, phase='done', ok=ok, saved=final if ok else None, home=home)
        self.bc(r)

    def cal_to_profile(self, i):
        # The LOADED profile is what the board puts back at power-on (boot profile) and on "Load profile". Without
        # this, a restart brought the old limits back and calibration looked like it never saved (found 2026-11-13).
        n = self.s['act']
        p = self.profiles.get(n) if n else None
        ch = p.get('ch') if isinstance(p, dict) else None
        if not isinstance(ch, list) or i >= len(ch):
            return ''
        c = self.ch[i]
        e = dict(ch[i]) if isinstance(ch[i], dict) else {}
        for k in limits.ALL:
            e[k] = c[k]
        e['rv'] = c['rv']
        ch = list(ch)
        ch[i] = e
        p = dict(p)                                      # profiles are replaced whole, never edited in place
        p['ch'] = ch
        self.profiles[n] = p
        self.save_now('profiles')
        self.hub.emit('prof')
        return n

    def m_cal_cancel(self, cl, m):
        if self.cal:
            self.cal_end('cancelled - previous limits kept')

    def cal_end(self, why):
        """Leave calibration: restore the snapshot limits (unless something else replaced the channel, e.g. a
        profile load) and the normal 'channels' save source. why=None means a normal finish (the caller saves)."""
        k = self.cal
        if not k:
            return
        self.cal = None
        i = k['i']
        c = self.ch[i]
        if c['mn'] == k['wmn'] and c['mx'] == k['wmx']:
            def back():
                for n in limits.ALL:
                    c[n] = k['old'][n]
                if why:                                  # cancelled: the old direction too
                    c['rv'] = k['rv0']
            self.eng.keep_still(i, back)
        if self.cal_gsrc:
            self.store.register('channels', self.cal_gsrc)
        self.eng.last[i] = None
        self.hub.emit('ch', [i])
        self.hub.emit('val')
        if why:
            self.log('CH%d calibration %s' % (i + 1, why))
            self.toast(None, 'Calibration ' + why, 'warn')
            self.cal_bc(why)

    async def cal_run(self):
        k = self.cal
        t = ticks_ms()
        while self.cal is k:
            await sleep_ms(STEP_MS)
            if self.cal is not k:
                break
            try:
                now = ticks_ms()
                dt = ticks_diff(now, t) / 1000.0
                t = now
                i = k['i']
                c = self.ch[i]
                if not c['en'] or not self.eng.master:
                    self.cal_end('stopped by E-STOP / joint OFF - previous limits kept')
                    break
                if not k['cl'].alive:
                    self.cal_end('cancelled: the phone left - previous limits kept')
                    break
                if ticks_diff(now, k['ta']) > IDLE_MS:
                    self.cal_end('cancelled after 2 minutes without a tap - previous limits kept')
                    break
                if not k['mv']:
                    continue
                if ticks_diff(now, k['th']) > HOLD_MS:
                    k['mv'] = False
                    self.eng.set_value(i, self.eng.cur[i], False)
                    self.hub.emit('val')
                    self.cal_bc('Stopped: lost contact with the phone')
                    continue
                v, tgt, st = c['v'], k['home'], k['sp'] * dt
                nv = tgt if abs(tgt - v) <= st else (v + st if tgt > v else v - st)
                self.eng.set_value(i, nv, False)
                self.hub.emit('val')
                if nv == tgt:
                    k['mv'] = False
                    self.cal_bc()
            except Exception as e:
                self.cal_end('error: %r' % e)
                break
