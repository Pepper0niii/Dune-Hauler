"""4.0 button assignment: any function on any pad button, one function per button, E-STOP never unassigned,
reset-to-defaults, saved in pad.json and effective at once. (The default mapping itself is the one test_pad.py drives.)"""
import os, json
from padtest import *
import padmap

DATA = os.path.join(HERE, 'testdata_assign')
TODAY = {'ps': 'estop', 'share': 'joints', 'cross': 'home', 'options': 'mode', 'l1': 'slower', 'down': 'slower',
         'r1': 'faster', 'up': 'faster', 'left': 'gm', 'right': 'gp'}


def asg(a, cl, b, f):
    n = len(cl.got)
    a.m_pad_btn(cl, {'t': 'pad_btn', 'b': b, 'f': f})
    return [m for m in cl.got[n:] if m.get('t') == 'toast']


cl = Cl()
a = start(DATA, cl)
bm = a.pad['bm']
check('default: today\'s mapping is kept', all(bm.get(k) == v for k, v in TODAY.items()), bm)
check('default: the new functions sit on buttons nothing else uses (Circle, Square, Triangle, L3, R3)',
      bm['circle'] == 'cr' and bm['square'] == 'cl' and bm['triangle'] == 'cf' and bm['l3'] == 'cb' and bm['r3'] == 'rec'
      and len(bm) == 15 and len(set(bm)) == 15, bm)
check('default: no recording is assigned to a button', not any(f[0] == 'p' and f != 'ps' for f in bm.values()))
check('default: the page gets the lists (functions, buttons, map)', a.padfn_msg()['bm'] == bm and len(a.padfn_msg()['b']) == 15
      and ('rec', 'Record') in [tuple(x) for x in a.padfn_msg()['f']])
check('default: the idle status message stays small (the map is sent separately)', len(json.dumps(a.pad_msg())) < 400,
      len(json.dumps(a.pad_msg())))

# --- an assigned function fires from its button, and only from it ---
lift = a.ch[1]
asg(a, cl, 'options', '')                                  # nothing on OPTIONS
asg(a, cl, 'triangle', 'mode')                             # Speed/Position mode now on Triangle (replaces Front coupler)
check('assigned: Triangle now has mode, OPTIONS nothing', a.pad['bm'].get('triangle') == 'mode' and 'options' not in a.pad['bm'])
check('assigned: effective at once (no restart), saved', a.pad['mode'] == 'spd' and os.path.exists(os.path.join(DATA, 'pad.json')))
press(a, m=ds4.OPTIONS)
check('fires only from its button: OPTIONS (now empty) does nothing', a.pad['mode'] == 'spd')
press(a, b=ds4.TRIANGLE)
check('fires only from its button: Triangle switches Speed -> Position', a.pad['mode'] == 'pos', a.pad['mode'])
press(a, b=ds4.TRIANGLE)
check('...and back', a.pad['mode'] == 'spd')
before = [c['v'] for c in a.ch]
ds4.set(b=ds4.CIRCLE)                                      # Circle = Right coupler still (v4.1: held = pressed)
run(a, 0.2)
check('a coupler button only moves its own coupler channel', a.ch[3]['v'] != before[3] and all(
    a.ch[i]['v'] == before[i] for i in range(16) if i != 3))
ds4.set(b=0)
run(a, 0.1)

# --- a taken button is freed, and it says so ---
n = len(cl.got)
msg = asg(a, cl, 'circle', 'home')                         # Circle was Right coupler
check('taken button: the old function is freed and the message says so', msg and 'Right coupler' in msg[0]['m']
      and 'freed' in msg[0]['m'] and 'now on no button' in msg[0]['m'], msg)
check('taken button: Circle has Home now, Right coupler is on no button', a.pad['bm']['circle'] == 'home'
      and 'cr' not in a.pad['bm'].values())
v3 = a.ch[3]['v']
a.eng.set_value(1, 1700)
press(a, b=ds4.CIRCLE)
run(a, 4.0)
check('Home from Circle: the arm glides to neutral', abs(lift['v'] - lift['c']) < 1, lift['v'])
check('the freed coupler does not fire from anywhere', a.ch[3]['v'] == v3)
msg = asg(a, cl, 'l1', 'home')                             # Slower is also on D-pad down: only L1 is taken from it
check('a function on two buttons: the message says it is still on the other one', msg and 'freed' in msg[0]['m']
      and 'now on no button' not in msg[0]['m'], msg)
check('...and it still works from the other button', a.pad['bm']['down'] == 'slower')
lv = a.pad['lvl']
press(a, d=ds4.DOWN)
check('...D-pad down still slower', a.pad['lvl'] == lv - 1, a.pad['lvl'])

# --- E-STOP can never be left unassigned ---
before = dict(a.pad['bm'])
msg = asg(a, cl, 'ps', '')
check('E-STOP: cannot be unassigned', a.pad['bm'] == before and msg and 'E-STOP must stay' in msg[0]['m'], msg)
msg = asg(a, cl, 'ps', 'home')
check('E-STOP: its button cannot be given to another function', a.pad['bm'] == before and msg and 'E-STOP' in msg[0]['m'], msg)
a.m_pad_cfg(cl, {'t': 'pad_cfg', 'd': {'bm': {k: v for k, v in before.items() if v != 'estop'}}})
check('E-STOP: a whole map without it is rejected too', a.pad['bm'] == before)
asg(a, cl, 'square', 'estop')                              # move it: first give it a second button
check('E-STOP: can be put on another button', a.pad['bm']['square'] == 'estop' and a.pad['bm']['ps'] == 'estop')
msg = asg(a, cl, 'ps', '')
check('E-STOP: now PS may be emptied (it is on Square)', 'ps' not in a.pad['bm'] and a.pad['bm']['square'] == 'estop')
ds4.LOG[:] = []
press(a, m=ds4.PS)
check('E-STOP: PS (empty) no longer stops', a.eng.master and a.ch[1]['en'])
press(a, b=ds4.SQUARE)
check('E-STOP: Square stops everything, also with PS empty', not a.ch[1]['en'] and not a.ch[3]['en'] and ds4.last('rumble')[1] == 400)
arm(a)
check('after E-STOP: SHARE 1 s starts again', a.ch[1]['en'])
msg = asg(a, cl, 'square', '')
check('E-STOP: the last button cannot be emptied', a.pad['bm']['square'] == 'estop' and msg and 'E-STOP must stay' in msg[0]['m'])

# --- bad requests are rejected, nothing changes ---
before = dict(a.pad['bm'])
for b, f in (('nope', 'home'), ('circle', 'fly'), ('circle', 'p9'), ('circle', 5), (None, 'home'), ('circle', 'p'), ('circle', 'p12345')):
    asg(a, cl, b, f)
check('bad button / function / missing recording / wrong types: rejected', a.pad['bm'] == before)
a.m_pad_cfg(cl, {'t': 'pad_cfg', 'd': {'bm': {'circle': 'home'}}})
a.m_pad_cfg(cl, {'t': 'pad_cfg', 'd': {'bm': 'x'}})
a.m_pad_cfg(cl, {'t': 'pad_cfg', 'd': {'bm': dict(before, nobutton='home')}})
check('bad whole maps rejected', a.pad['bm'] == before)

# --- survives a restart; written only when it differs from the defaults ---
a.store.flush()
b = make_app(DATA)
check('mapping survives a restart', b.pad['bm'] == before, b.pad['bm'])
pj = os.path.join(DATA, 'pad.json')
check('pad.json holds the map now (changed)', 'bm' in json.load(open(pj)))

# --- reset to defaults ---
a.m_pad_btnreset(cl, {'t': 'pad_btnreset'})
check('reset: today\'s mapping and the new defaults are back', a.pad['bm'] == padmap.DEFAULT_BM and a.pad['bm'] is not padmap.DEFAULT_BM, a.pad['bm'])
c = make_app(DATA)
check('reset: also after a restart; pad.json is small again', c.pad['bm'] == padmap.DEFAULT_BM and 'bm' not in json.load(open(pj))
      and os.path.getsize(pj) < 300, os.path.getsize(pj))
ds4.LOG[:] = []
press(a, m=ds4.PS)
check('reset: PS is E-STOP again', not a.ch[1]['en'])

# --- calibration: the controller can only E-STOP, whatever is assigned ---
arm(a)
a.cal = {'x': 1}
lv, v3, v5 = a.pad['lvl'], a.ch[3]['v'], a.ch[5]['v']
a.pad_set({'lvl': 2})
press(a, d=ds4.UP)
press(a, b=ds4.TRIANGLE)
press(a, b=ds4.CIRCLE)
check('during a calibration the other buttons do nothing', a.pad['lvl'] == 2 and a.ch[3]['v'] == v3 and a.ch[5]['v'] == v5)
press(a, m=ds4.PS)
check('...but E-STOP still works', not a.ch[1]['en'])
a.cal = None

print()
print('%d failure(s)' % len(fails))
raise SystemExit(1 if fails else 0)
