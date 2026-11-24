"""4.0 couplers: four servo couplers (right, left, front, back) on free PCA9685 channels; a button moves one to its
other end (channel min <-> max from the calibration), and nothing else."""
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
for name, bit, ch in BUT:
    snap = [(c['v'], c['en']) for c in a.ch]
    b = {'b': bit}
    press(a, **b)
    now = [(c['v'], c['en']) for c in a.ch]
    check('%s coupler: moves CH%d to its max end and nothing else' % (name, ch + 1),
          now[ch][0] == 2000 and all(now[i] == snap[i] for i in range(16) if i != ch), (snap[ch], now[ch]))
    press(a, **b)
    check('%s coupler: second press moves it back to the min end' % name, a.ch[ch]['v'] == 1000, a.ch[ch]['v'])
    press(a, **b)
    press(a, **b)
    check('%s coupler: and so on (max, then min again)' % name, a.ch[ch]['v'] == 1000)
press(a, b=ds4.CIRCLE)
press(a, b=ds4.TRIANGLE)
check('two different couplers are independent', a.ch[3]['v'] == 2000 and a.ch[5]['v'] == 2000 and a.ch[4]['v'] == 1000
      and a.ch[6]['v'] == 1000)
check('the arm joints were not touched by any coupler', a.ch[1]['v'] == 1500 and a.ch[2]['v'] == 1500)

# --- limits: the coupler ends are the calibrated ends; a narrower calibration moves the ends ---
a.change_limits(3, {'mn': 1200, 'c': 1500, 'mx': 1800}, True)
a.eng.set_value(3, 1200)
press(a, b=ds4.CIRCLE)
check('uses the existing calibration: the new max end', a.ch[3]['v'] == 1800, a.ch[3]['v'])
a.eng.set_value(3, 1500.0)
press(a, b=ds4.CIRCLE)
check('from the middle it goes to the max end, then back', a.ch[3]['v'] == 1800)
a.eng.set_value(3, 1700.0)
press(a, b=ds4.CIRCLE)
check('from the upper half it goes to the min end', a.ch[3]['v'] == 1200, a.ch[3]['v'])

# --- a coupler in a sync group moves only its own channel ---
a.eng.cfg(4, {'g': 7})
a.eng.cfg(5, {'g': 7})
v5 = a.ch[5]['v']
press(a, b=ds4.SQUARE)
check('a coupler never drags its sync-group mates', a.ch[5]['v'] == v5 and a.ch[4]['v'] != 1000, (a.ch[4]['v'], a.ch[5]['v']))
a.eng.cfg(4, {'g': 0})
a.eng.cfg(5, {'g': 0})

# --- off / E-STOP: nothing moves ---
v = a.ch[3]['v']
ds4.LOG[:] = []
press(a, m=ds4.PS)
check('E-STOP switched the couplers off too', not a.ch[3]['en'])
ds4.LOG[:] = []
press(a, b=ds4.CIRCLE)
check('after E-STOP a coupler button does nothing (a short buzz)', a.ch[3]['v'] == v and ds4.last('rumble'), ds4.LOG)
arm(a)
check('SHARE 1 s: back on', a.ch[3]['en'])
press(a, b=ds4.CIRCLE)
check('...and it moves again', a.ch[3]['v'] != v)
a.eng.set_en([3], False)
v = a.ch[3]['v']
press(a, b=ds4.CIRCLE)
check('that channel switched off: its button does nothing', a.ch[3]['v'] == v)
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
press(a, b=ds4.CIRCLE)
check('editable: Right coupler now drives CH10 and not CH4', a.ch[9]['v'] == 2000 and a.ch[3]['v'] == before[3]
      and all(a.ch[i]['v'] == before[i] for i in range(16) if i != 9), (a.ch[9]['v'], a.ch[3]['v']))
before = dict(cp=list(a.pad['cp']))
for bad in ([3, 3, 5, 6], [3, 4, 5], [3, 4, 5, 16], [3, 4, 5, 'x'], [3, 4, 5, 6.5], 'x', [-2, 4, 5, 6]):
    a.m_pad_cfg(cl, {'t': 'pad_cfg', 'd': {'cp': bad}})
check('editable: duplicates / short / out of range / text rejected', a.pad['cp'] == before['cp'], a.pad['cp'])
check('...with a message for the duplicate', any('own channel' in t for t in cl.toasts()))
a.m_pad_cfg(cl, {'t': 'pad_cfg', 'd': {'cp': [-1, -1, 5, 6]}})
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
