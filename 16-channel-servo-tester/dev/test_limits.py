"""v2.0.0 regression tests for channel limits (min / home / max): one function, by name, all-or-nothing, saved safely.
(a) the reported bug: typing Max alone must never change Home or Min, and a rejected value must say why
(b) every field alone on every channel changes only that field
(c) invalid values are rejected and change nothing (memory AND flash)
(d) a power cut / failed write in the middle of a save leaves the old values intact"""
import os, sys, json, copy, shutil
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '..', 'src'))
sys.path.insert(0, HERE)
import app as appmod
import store as storemod
import limits
from sim import SimHw

DATA = os.path.join(HERE, 'testdata_lim')
WWW = os.path.join(HERE, '..', 'src', 'www')
fails = []


def check(name, cond, extra=''):
    print(('PASS ' if cond else 'FAIL ') + name + (' ' + str(extra) if not cond else ''))
    if not cond:
        fails.append(name)


class Phone:
    def __init__(self):
        self.got = []
        self.alive = True

    def send(self, m):
        self.got.append(m)


def make():
    hw = SimHw()
    hw.locked = False
    return appmod.App(hw, DATA, WWW, port=8151, captive=False)


def lim(a, i, d):
    p = Phone()
    a.m_lim(p, {'t': 'lim', 'i': i, 'd': d, 'q': 7})
    r = [m for m in p.got if m.get('t') == 'limr']
    return r[-1] if r else None


def L(c):
    return [c['fmn'], c['mn'], c['c'], c['mx'], c['fmx']]


def on_flash(i):
    with open(os.path.join(DATA, 'channels.json')) as f:
        return L(json.load(f)[i])


shutil.rmtree(DATA, ignore_errors=True)
a = make()

# ---------- (a) the reported bug ----------
r = lim(a, 2, {'mn': 1500, 'c': 1500, 'mx': 2000})
check('setup min 1500 home 1500 max 2000', r['ok'] and L(a.ch[2])[1:4] == [1500, 1500, 2000], r)
r = lim(a, 2, {'mx': 1500})
check('(a) max 1500 = min 1500 is REJECTED, not silently dropped', r['ok'] is False and 'Min 1500 must be below Max 1500' in r['e'], r)
check('(a) nothing changed after the rejection', L(a.ch[2])[1:4] == [1500, 1500, 2000], a.ch[2])
check('(a) reply carries the stored values for the page', r['v']['mx'] == 2000 and r['v']['c'] == 1500 and r['q'] == 7, r)
r = lim(a, 3, {'mn': 1000, 'c': 1200, 'mx': 2000})
r = lim(a, 3, {'mx': 1500})
check('(a) max alone -> 1500: min and home unchanged', r['ok'] and L(a.ch[3])[1:4] == [1000, 1200, 1500], a.ch[3])
r = lim(a, 3, {'mx': 1100})
check('(a) max below home is rejected, home is NOT dragged along', not r['ok'] and L(a.ch[3])[1:4] == [1000, 1200, 1500], (r, a.ch[3]))
check('(a) message names both fields', 'Home 1200 must not be above Max 1100' in r['e'], r['e'])

# ---------- (b) each field alone, every channel ----------
ok = True
for i in range(16):
    lim(a, i, {'mn': 1000, 'c': 1500, 'mx': 2000})
for i in range(16):
    for k, v in (('mn', 1100), ('c', 1600), ('mx', 1900)):
        before = copy.deepcopy(a.ch)
        r = lim(a, i, {k: v})
        for j in range(16):
            for kk in a.ch[j]:
                want = v if (j == i and kk == k) else before[j][kk]
                if a.ch[j][kk] != want:
                    ok = False
                    print('  changed: ch%d %s %r -> %r (set %s=%d on ch%d)' % (j, kk, before[j][kk], a.ch[j][kk], k, v, i))
        if not r['ok']:
            ok = False
            print('  rejected:', i, k, v, r['e'])
check('(b) setting one field on one channel changes nothing else (16 ch x 3 fields)', ok)
check('(b) values are on flash immediately', on_flash(15)[1:4] == [1100, 1600, 1900], on_flash(15))

# ---------- (c) invalid values change nothing ----------
lim(a, 4, {'mn': 1000, 'c': 1500, 'mx': 2000})
bad = [({'mn': 1600}, 'min above home'), ({'c': 2100}, 'home above max'), ({'mx': 2600}, 'max beyond factory'),
       ({'mn': 400}, 'min below factory'), ({'mx': 'abc'}, 'text'), ({'mx': ''}, 'empty'), ({'mx': ' '}, 'blank'),
       ({'mx': None}, 'null'), ({'mx': float('nan')}, 'NaN'), ({'mx': float('inf')}, 'infinity'),
       ({'mn': -5}, 'negative'), ({'mn': '-5'}, 'negative text'), ({'mx': 1500.5}, 'decimal'), ({'mx': '1500.5'}, 'decimal text'),
       ({'mx': '1e3'}, 'exponent'), ({'mx': True}, 'boolean'), ({'mx': [1500]}, 'list'), ({'fmx': 3000}, 'factory not editable'),
       ({'zz': 1}, 'unknown field'), ({}, 'empty change'), ('mx=1500', 'not an object'),
       ({'mn': 1200, 'mx': 1100}, 'whole set inconsistent')]
snap = copy.deepcopy(a.ch)
flash = open(os.path.join(DATA, 'channels.json')).read()
allbad = True
for d, why in bad:
    r = lim(a, 4, d)
    if r is None or r['ok'] or not r['e']:
        allbad = False
        print('  NOT rejected:', why, r)
check('(c) %d kinds of invalid input are all rejected with a message' % len(bad), allbad)
check('(c) memory unchanged after all rejections', a.ch == snap)
check('(c) flash unchanged after all rejections', open(os.path.join(DATA, 'channels.json')).read() == flash)
for i in (16, -1, 'x', None, 1.5):
    r = lim(a, i, {'mx': 1500})
    check('(c) bad channel %r rejected' % (i,), r and not r['ok'] and a.ch == snap, r)
r = lim(a, 4, {'mx': '1800'})
check('text of digits is a whole number and accepted', r['ok'] and a.ch[4]['mx'] == 1800 and isinstance(a.ch[4]['mx'], int), a.ch[4])
check('to_int is strict', [limits.to_int(x) for x in (5, 5.0, '7', ' 8 ', 5.5, '5.0', '', 'a', True, None)] ==
      [5, 5, 7, 8, None, None, None, None, None, None])

# the generic channel config message can no longer touch limits
a.m_cfg(Phone(), {'t': 'cfg', 'i': 4, 'd': {'mn': 600, 'mx': 2400, 'c': 700, 'n': 'Named'}})
check('cfg ignores mn/mx/c (only lim changes limits), other fields still work', L(a.ch[4])[1:4] == [1000, 1500, 1800] and a.ch[4]['n'] == 'Named', a.ch[4])
# every pulse is clipped to the limits, even with trim
a.m_cfg(Phone(), {'t': 'cfg', 'i': 4, 'd': {'tr': 900}})
a.eng.cur[4] = 1800
us = a.eng.counts(4) * a.eng.tick_us
check('trim cannot push a pulse past max', us <= 1800 + a.eng.tick_us, us)

# ---------- (d) power loss / failed write during a save ----------
lim(a, 5, {'mn': 1000, 'c': 1500, 'mx': 2000})
real_dump = storemod.json.dump


def half_dump(obj, f):
    s = json.dumps(obj)
    f.write(s[:len(s) // 2])
    raise OSError('power lost')


storemod.json.dump = half_dump
r = lim(a, 5, {'mx': 1700})
storemod.json.dump = real_dump
check('(d) failed save -> change refused with a message', r['ok'] is False and 'nothing changed' in r['e'], r)
check('(d) memory rolled back', L(a.ch[5])[1:4] == [1000, 1500, 2000], a.ch[5])
check('(d) flash still has the old values', on_flash(5)[1:4] == [1000, 1500, 2000], on_flash(5))
check('(d) half-written .tmp is left aside, not used', os.path.exists(os.path.join(DATA, 'channels.json.tmp')))
b = make()
check('(d) after the "reboot" the old values are there', L(b.ch[5])[1:4] == [1000, 1500, 2000], b.ch[5])
# main file destroyed by a power cut during the rename -> restored from .bak
lim(b, 6, {'mn': 1100, 'c': 1500, 'mx': 1900})
lim(b, 6, {'mx': 1950})
with open(os.path.join(DATA, 'channels.json'), 'w') as f:
    f.write('{"broken')
c = make()
check('(d) damaged channels.json -> restored from the .bak copy', 'channels' in c.store.restored and L(c.ch[6])[1:4] == [1100, 1500, 1900], c.ch[6])
check('(d) the damaged main file is rewritten from the restored copy at once', on_flash(6)[1:4] == [1100, 1500, 1900], on_flash(6))
check('(d) the restore is logged', any('damaged' in x for x in str(c.logs).split('\\n')), c.logs[-3:])
# read-back check: a write that comes back different is refused
real_load = storemod.json.load
mx7 = c.ch[7]['mx']
storemod.json.load = lambda f: {'not': 'what was written'}
r = lim(c, 7, {'mx': 2100})
storemod.json.load = real_load
check('(d) read-back mismatch -> refused, nothing changed', not r['ok'] and c.ch[7]['mx'] == mx7 and on_flash(7)[3] == mx7, (r, c.ch[7]['mx']))

# ---------- old decimal limits (v1.x / the v18 profile) are narrowed to whole numbers ----------
ch = {'m': 'servo', 'mn': 1270.4, 'c': 1500, 'mx': 1714.8, 'v': 1500}
check('repair rounds inward: 1270.4 -> 1271, 1714.8 -> 1714', limits.repair(ch) == '' and (ch['mn'], ch['mx']) == (1271, 1714), ch)
ch = {'m': 'servo', 'mn': 2000, 'c': 1500, 'mx': 1000, 'v': 1500}
check('broken stored limits -> mode defaults + reason', limits.repair(ch) != '' and L(ch) == [500, 500, 1500, 2500, 2500], ch)
# mode change is the one deliberate full reset
c.m_cfg(Phone(), {'t': 'cfg', 'i': 8, 'd': {'m': 'pwm'}})
check('mode change resets limits to that mode', L(c.ch[8]) == [0, 0, 0, 100, 100], c.ch[8])

shutil.rmtree(DATA, ignore_errors=True)
print('\n%d failure(s)' % len(fails))
sys.exit(1 if fails else 0)
