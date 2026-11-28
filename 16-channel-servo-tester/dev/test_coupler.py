"""4.1 couplers: four couplers (right, left, front, back) on free PCA9685 channels; HOLD a button = its channel at the
max end (pressed), let go = min end (released). Opposite pairs never together; Digital mode works (optocouplers)."""
import os, json
from padtest import *

DATA = os.path.join(HERE, 'testdata_coupler')
cl = Cl()
a = start(DATA, cl)
check('default channels: the first four unused after the clamp (lift CH2, grip CH3): CH4 CH5 CH6 CH7 in the order right, left, front, back',
      a.pad['cp'] == [3, 4, 5, 6], a.pad['cp'])
check('...and the clamp\'s own joints are not among them', not {a.pad['ls'], a.pad['tr'], a.pad['rs']} & set(a.pad['cp']))
check('SHARE 1 s switched the couplers on with the joints', all(a.ch[i]['en'] for i in (1, 2, 3, 4, 5, 6)) and not a.ch[7]['en'])
for i in range(3, 7):
    ok, e = a.change_limits(i, {'fmn': 500, 'mn': 1000, 'c': 1500, 'mx': 2000, 'fmx': 2500}, True)
    a.eng.set_value(i, 1000)                              # start at the min end
    check('CH%d calibrated 1000..2000' % (i + 1), ok, e)
BUT = (('right', ds4.CIRCLE, 3), ('left', ds4.SQUARE, 4), ('front', ds4.TRIANGLE, 5), ('back', ds4.L3, 6))


def hold(a, secs=0.3, **kw):
    ds4.set(**kw)
    run(a, secs)


def release(a):
    ds4.set(b=0, d=0, m=0)
    run(a, 0.06)


# --- v4.1: HOLD to press, let go = released ---
for name, bit, ch in BUT:
    snap = [(c['v'], c['en']) for c in a.ch]
    hold(a, b=bit)
    now = [(c['v'], c['en']) for c in a.ch]
    check('%s coupler: held = CH%d at its max end (pressed) and nothing else moved' % (name, ch + 1),
          now[ch][0] == 2000 and all(now[i] == snap[i] for i in range(16) if i != ch), (snap[ch], now[ch]))
    run(a, 1.0)
    check('%s coupler: still pressed while the button stays down' % name, a.ch[ch]['v'] == 2000)
    release(a)
    check('%s coupler: let go = back to the min end (released)' % name, a.ch[ch]['v'] == 1000, a.ch[ch]['v'])
    press(a, b=bit)
    check('%s coupler: a short tap does not latch (released after it)' % name, a.ch[ch]['v'] == 1000)
hold(a, b=ds4.CIRCLE | ds4.TRIANGLE)
check('right + front together (turning while driving) both pressed', a.ch[3]['v'] == 2000 and a.ch[5]['v'] == 2000
      and a.ch[4]['v'] == 1000 and a.ch[6]['v'] == 1000)
release(a)
check('...and both released together', a.ch[3]['v'] == 1000 and a.ch[5]['v'] == 1000)
check('the arm joints were not touched by any coupler', a.ch[1]['v'] == 1500 and a.ch[2]['v'] == 1500)

# --- interlock: opposite buttons never pressed together ---
hold(a, b=ds4.CIRCLE)
hold(a, b=ds4.CIRCLE | ds4.SQUARE)
check('right held, then left added: both released (never right + left)', a.ch[3]['v'] == 1000 and a.ch[4]['v'] == 1000,
      (a.ch[3]['v'], a.ch[4]['v']))
hold(a, b=ds4.SQUARE)
check('...let go of right: left alone is pressed', a.ch[4]['v'] == 2000 and a.ch[3]['v'] == 1000)
release(a)
hold(a, b=ds4.TRIANGLE | ds4.L3)
check('front + back together: neither pressed', a.ch[5]['v'] == 1000 and a.ch[6]['v'] == 1000)
release(a)

# --- the ends come from the calibration ---
a.change_limits(3, {'mn': 1200, 'c': 1500, 'mx': 1800}, True)
a.eng.set_value(3, 1200)
hold(a, b=ds4.CIRCLE)
check('uses the calibration: pressed = the new max end', a.ch[3]['v'] == 1800, a.ch[3]['v'])
release(a)
check('...released = the new min end', a.ch[3]['v'] == 1200, a.ch[3]['v'])

# --- Digital mode (optocoupler): full on while held, full off after ---
a.eng.cfg(3, {'m': 'dig'})
a.eng.set_en([3], True)
a.eng.set_value(3, 0)
check('CH4 in Digital mode, off', a.ch[3]['m'] == 'dig' and a.ch[3]['v'] == 0, (a.ch[3]['m'], a.ch[3]['v']))
ds4.LOG[:] = []
hold(a, b=ds4.CIRCLE)
check('Digital coupler: held = output on (1), no error buzz', a.ch[3]['v'] == 1
      and not ds4.last('rumble'), (a.ch[3]['v'], ds4.LOG))
release(a)
check('Digital coupler: let go = output off (0)', a.ch[3]['v'] == 0)
check('Digital channels are still kept away from the sticks', not a.pad_ok(3))

# --- a coupler in a sync group moves only its own channel ---
a.eng.cfg(4, {'g': 7})
a.eng.cfg(5, {'g': 7})
v5 = a.ch[5]['v']
hold(a, b=ds4.SQUARE)
check('a coupler never drags its sync-group mates', a.ch[5]['v'] == v5 and a.ch[4]['v'] == 2000, (a.ch[4]['v'], a.ch[5]['v']))
release(a)
a.eng.cfg(4, {'g': 0})
a.eng.cfg(5, {'g': 0})

# --- safety: E-STOP / lost controller release, nothing comes back pressed ---
hold(a, b=ds4.CIRCLE)
check('(pressed before the E-STOP)', a.ch[3]['v'] == 1)
ds4.set(b=ds4.CIRCLE, m=ds4.PS)
run(a, 0.1)
check('E-STOP switched the couplers off and released them', not a.ch[3]['en'] and a.ch[3]['v'] == 0)
ds4.set(b=ds4.CIRCLE, m=0)
run(a, 0.2)
check('Circle still held after the E-STOP: nothing pressed', a.ch[3]['v'] == 0)
release(a)
ds4.LOG[:] = []
press(a, b=ds4.CIRCLE)
check('after E-STOP a coupler button does nothing (a short buzz)', a.ch[3]['v'] == 0 and ds4.last('rumble'), ds4.LOG)
arm(a)
check('SHARE 1 s: back on, still released', a.ch[3]['en'] and a.ch[3]['v'] == 0)
hold(a, b=ds4.CIRCLE)
check('...and it presses again', a.ch[3]['v'] == 1)
ds4.disconnect()
run(a, 0.2)
check('controller lost while held: released and off', a.ch[3]['v'] == 0 and not a.ch[3]['en'])
ds4.connect()
ds4.set(b=ds4.CIRCLE)
run(a, 0.2)
check('reconnected with Circle down: nothing pressed', a.ch[3]['v'] == 0)
release(a)
arm(a)
a.eng.set_en([3], False)
ds4.LOG[:] = []
hold(a, b=ds4.CIRCLE)
check('that channel switched off: its button only buzzes', a.ch[3]['v'] == 0 and ds4.last('rumble'))
a.eng.set_en([3], True)
run(a, 0.3)
check('a button held while its channel came back on does not press until pressed again', a.ch[3]['v'] == 0)
release(a)
hold(a, b=ds4.CIRCLE)
check('...pressed again: on', a.ch[3]['v'] == 1)
release(a)
a.eng.cfg(3, {'m': 'servo'})
a.change_limits(3, {'fmn': 500, 'mn': 1000, 'c': 1500, 'mx': 2000, 'fmx': 2500}, True)
a.eng.set_en([3], True)

# --- editable in the app, no reflash ---
a.m_pad_cfg(cl, {'t': 'pad_cfg', 'd': {'cp': [9, 8, 7, 10]}})
check('editable: new channels accepted at once', a.pad['cp'] == [9, 8, 7, 10], a.pad['cp'])
a.change_limits(9, {'mn': 1000, 'c': 1500, 'mx': 2000}, True)
arm(a)                                                    # (the new channels are switched on by SHARE 1 s off / on)
arm(a)
a.eng.set_en([9, 8, 7, 10], True)
a.eng.set_value(9, 1000)
before = [c['v'] for c in a.ch]
hold(a, b=ds4.CIRCLE)
check('editable: Right coupler now drives CH10 and not CH4', a.ch[9]['v'] == 2000 and a.ch[3]['v'] == before[3]
      and all(a.ch[i]['v'] == before[i] for i in range(16) if i != 9), (a.ch[9]['v'], a.ch[3]['v']))
before = dict(cp=list(a.pad['cp']))
for bad in ([3, 3, 5, 6], [3, 4, 5], [3, 4, 5, 16], [3, 4, 5, 'x'], [3, 4, 5, 6.5], 'x', [-2, 4, 5, 6]):
    a.m_pad_cfg(cl, {'t': 'pad_cfg', 'd': {'cp': bad}})
check('editable: duplicates / short / out of range / text rejected', a.pad['cp'] == before['cp'], a.pad['cp'])
check('...with a message for the duplicate', any('own channel' in t for t in cl.toasts()))
a.m_pad_cfg(cl, {'t': 'pad_cfg', 'd': {'cp': [-1, -1, 5, 6]}})
release(a)
check('a coupler may be set to "none" (-1), twice if you like', a.pad['cp'] == [-1, -1, 5, 6])
v = [c['v'] for c in a.ch]
press(a, b=ds4.CIRCLE)
check('...and its button does nothing', [c['v'] for c in a.ch] == v)
a.m_pad_cfg(cl, {'t': 'pad_cfg', 'd': {'cp': [9, 8, 7, 10]}})
a.store.flush()
b = make_app(DATA)
check('the channels survive a restart', b.pad['cp'] == [9, 8, 7, 10], b.pad['cp'])
check('...and are only written to pad.json when they differ from the defaults', 'cp' in json.load(open(os.path.join(DATA, 'pad.json'))))
a.m_pad_cfg(cl, {'t': 'pad_cfg', 'd': {'cp': [3, 4, 5, 6]}})
check('back to the defaults: not written any more', 'cp' not in json.load(open(os.path.join(DATA, 'pad.json'))))

print()
print('%d failure(s)' % len(fails))
raise SystemExit(1 if fails else 0)
