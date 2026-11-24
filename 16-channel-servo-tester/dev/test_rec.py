"""4.0 record and play: Record toggles recording, every change of the arm joints is kept with its timing, each recording
is its own small file, only the playing one is in RAM, playback eases in and keeps the timing, stops on every bad case,
low flash refuses a new recording and keeps the old ones."""
import os, gc, json, tracemalloc
from padtest import *
import rec as recmod

DATA = os.path.join(HERE, 'testdata_rec')


def toasts(cl):
    return cl.toasts()


def rumbles():
    return [e[1:] for e in ds4.LOG if e[0] == 'rumble']


def files():
    return sorted(f for f in os.listdir(DATA) if f.startswith('rec'))


def asg(a, cl, b, f):
    a.m_pad_btn(cl, {'t': 'pad_btn', 'b': b, 'f': f})


def play(a, maxs=40, **btn):
    """Press a Play button; run until it stops. Returns (samples while replaying [(ms since replay start, lift, grip)],
    biggest move of one step while easing in)."""
    old = {k: ds4.S[k] for k in btn}
    ds4.set(**btn)
    run(a, 0.02)
    ds4.set(**old)
    tr, jumps, n = [], [0], 0
    prev = (a.ch[1]['v'], a.ch[2]['v'])
    while a.rr['m'] and n < maxs * 50:
        run(a, 0.02)
        n += 1
        cur = (a.ch[1]['v'], a.ch[2]['v'])
        if a.rr['m'] == 'ease':
            jumps.append(max(abs(cur[0] - prev[0]), abs(cur[1] - prev[1])))
        elif a.rr['m'] == 'play':
            tr.append((T[0] - a.rr['t0'], cur[0], cur[1]))
        prev = cur
    return tr, max(jumps)


def rec_poses(a, poses, gap=0.5):
    """Press Record, set each pose (a phone-style jump) with gap seconds before and after, press Record again."""
    a.eng.set_value(1, poses[0][0])
    a.eng.set_value(2, poses[0][1])
    press(a, b=ds4.R3)
    for p in poses[1:]:
        run(a, gap)
        a.eng.set_value(1, p[0])
        a.eng.set_value(2, p[1])
        run(a, gap)
    press(a, b=ds4.R3)


def at(tr, ms):
    for t, l, g in tr:
        if t >= ms:
            return l, g
    return tr[-1][1:]


cl = Cl()
a = start(DATA, cl)
lift, grip = a.ch[1], a.ch[2]
check('no recordings at the start, none assigned to a button', a.recs == {} and not [f for f in a.pad['bm'].values() if f[0] == 'p' and f != 'ps'])
check('idle: the status message has no REC / PLAY', 'rec' not in a.pad_msg() and len(json.dumps(a.pad_msg())) < 400)

# ---------------- a real take with the sticks: lift up, pause, grip closes, pause, lift down ----------------
ds4.LOG[:] = []
press(a, b=ds4.R3)
check('Record: first press starts it (rumble), status REC + name', a.rr['m'] == 'rec' and a.pad_msg().get('rec') == 'REC'
      and a.pad_msg().get('rn') == 'Rec 1' and ds4.last('rumble')[1:] == (100, 180), (a.rr['m'], ds4.LOG))
t0 = a.rr['t0']
orig = {}


def go(secs, **st):
    ds4.set(**st)
    for _ in range(int(secs / 0.02)):
        run(a, 0.02)
        orig[T[0] - t0] = (lift['v'], grip['v'])


go(1.0, ly=-512)
P1 = lift['v']
go(1.0, ly=0)
go(0.6, r2=1023)
P2 = grip['v']
go(0.8, r2=0)
go(0.8, ly=511)
P3 = lift['v']
go(0.5, ly=0)
ds4.LOG[:] = []
press(a, b=ds4.R3)
check('Record: second press saves it as Rec 1 (rumble)', a.rr['m'] == '' and 1 in a.recs and a.recs[1][0] == 'Rec 1'
      and os.path.exists(os.path.join(DATA, 'rec1.json')) and (250, 200) in rumbles(), (a.rr['m'], a.recs, rumbles()))
check('the status is clear again', 'rec' not in a.pad_msg())
o = json.load(open(os.path.join(DATA, 'rec1.json')))
npts = len(o['d']) // 3
check('the file keeps the arm joints (lift CH2, grip CH3) and many points, not just the last pose', o['j'] == [1, 2] and npts >= 20
      and o['n'] == 'Rec 1', (o['j'], npts))
size1 = os.path.getsize(os.path.join(DATA, 'rec1.json'))
print('     typical take: %d points, %.1f s, %d bytes' % (npts, a.recs[1][2], size1))
check('a typical take is small (< 1000 bytes)', size1 < 1000, size1)
check('...and no second copy (.bak) or leftover (.tmp) is kept', files() == ['rec1.json'], files())
poses_ok = P1 > 1700 and P2 > 1700 and P3 < P1 - 150
check('the take really had three poses (lift up, grip closed, lift down)', poses_ok, (P1, P2, P3))

# ---------------- play it back ----------------
asg(a, cl, 'square', 'p1')
check('a recording can be put on any button; the old function (Left coupler) is freed', a.pad['bm']['square'] == 'p1'
      and 'cl' not in a.pad['bm'].values() and any('Left coupler' in t for t in toasts(cl)))
a.eng.set_value(1, 1400)
a.eng.set_value(2, 1100)
cv0 = [a.ch[i]['v'] for i in range(3, 7)]
ds4.LOG[:] = []
tr, jump = play(a, b=ds4.SQUARE)
check('Play: eases to the first pose, no jump (biggest step %.1f us)' % jump, jump < 15, jump)
check('Play: it started and stopped with a rumble', (100, 180) in rumbles() and (250, 200) in rumbles(), rumbles())
check('Play: finished by itself, status clear', a.rr['m'] == '' and 'rec' not in a.pad_msg())
dur_o, dur_r = max(orig) / 1000.0, tr[-1][0] / 1000.0
check('Play: the whole take takes as long as it did (%.2f s vs %.2f s, within 20%%)' % (dur_o, dur_r), abs(dur_r - dur_o) <= 0.2 * dur_o)
worst = max(max(abs(l - orig[min(orig, key=lambda k: abs(k - t))][0]), abs(g - orig[min(orig, key=lambda k: abs(k - t))][1])) for t, l, g in tr)
check('Play: the path follows the original (worst difference %.1f us)' % worst, worst < 35, worst)


def arrive(series, idx, val, after=0, tol=6):
    for t, l, g in series:
        if t > after and abs((l, g)[idx] - val) <= tol:
            return t
    return None


otr = [(k, v[0], v[1]) for k, v in sorted(orig.items())]
checks, after_o, after_p = [], 0, 0
for name, idx, val in (('lift up', 0, P1), ('grip closed', 1, P2), ('lift down', 0, P3)):
    to, tp = arrive(otr, idx, val, after_o), arrive(tr, idx, val, after_p)
    checks.append((name, to, tp))
    after_o, after_p = to or 0, tp or 0
ok = all(to and tp and abs(tp - to) <= 0.2 * to for _, to, tp in checks)
check('Play: it goes through the poses in order, each reached on time (within 20%%): %s' % checks, ok and checks[0][2] < checks[1][2] < checks[2][2], checks)
pause = [(t, l) for t, l, g in tr if 1300 <= t <= 1900]
check('Play: the pause is a pause (the lift holds still for 1 s)', max(l for _, l in pause) - min(l for _, l in pause) < 8, pause[:2])
check('Play: the couplers did not move', [a.ch[i]['v'] for i in range(3, 7)] == cv0)

# ---------------- stop with a Play button; every other bad case ----------------
def ensure_armed():
    if not (a.eng.master and a.ch[1]['en'] and a.ch[2]['en']):    # (SHARE held again would switch them OFF)
        arm(a)


def start_play(n_btn=ds4.SQUARE, steps=1.0):
    a.eng.set_value(1, 1400)
    a.eng.set_value(2, 1100)
    ds4.set(b=n_btn)
    run(a, 0.04)
    ds4.set(b=0)
    run(a, steps)


start_play(steps=0.5)
check('Play: running (easing in)', a.rr['m'] in ('ease', 'play') and a.pad_msg().get('rec') == 'PLAY' and a.pad_msg().get('rn') == 'Rec 1', a.rr['m'])
ds4.LOG[:] = []
press(a, b=ds4.SQUARE)
v = (lift['v'], grip['v'])
run(a, 0.5)
check('a Play button during playback stops it (rumble), the arm stays where it is', a.rr['m'] == '' and (250, 200) in rumbles()
      and (lift['v'], grip['v']) == v, (a.rr['m'], rumbles()))
check('...and the joints are still on', lift['en'] and grip['en'])

asg(a, cl, 'triangle', 'p1')          # a second Play button: any Play button stops it
start_play(steps=0.5)
press(a, b=ds4.TRIANGLE)
check('ANY Play button stops it', a.rr['m'] == '')

for name, how in (('E-STOP (PS)', lambda: press(a, m=ds4.PS)),
                  ('E-STOP from a phone', lambda: a.do_estop('phone')),
                  ('controller lost (disconnected)', lambda: (ds4.disconnect(), run(a, 0.3))),
                  ('controller lost (no signal for 1 s)', lambda: (ds4.set(frozen=True), run(a, 1.3))),
                  ('a joint switched off', lambda: a.eng.set_en([2], False)),
                  ('the output switched off', lambda: a.eng.set_master(False))):
    if not ds4.S['con']:
        ds4.connect()
        run(a, 0.2)
    ds4.set(frozen=False)
    run(a, 0.2)                                           # (a button held while the signal comes back does nothing)
    ensure_armed()
    start_play(steps=0.8)
    was = a.rr['m']
    how()
    run(a, 0.2)
    v = (lift['v'], grip['v'])
    run(a, 1.0)
    check('playback stops on %s (and the arm does not move on)' % name, was in ('ease', 'play') and a.rr['m'] == '' and (lift['v'], grip['v']) == v,
          (was, a.rr['m']))
    check('...nothing of it stays in RAM', not any(k in a.rr for k in ('t', 'v', 'j')))
ds4.set(frozen=False)
if not ds4.S['con']:
    ds4.connect()
run(a, 0.2)
ensure_armed()
check('after all that: SHARE 1 s and it plays again', lift['en'] and grip['en'])
a.cal = {'x': 1}
start_play(steps=0.3)
check('during a calibration Play does nothing', a.rr['m'] == '')
a.cal = None

# ---------------- Play refused when it cannot run ----------------
a.eng.set_en([1], False)
ds4.LOG[:] = []
ds4.set(b=ds4.SQUARE)
run(a, 0.04)
ds4.set(b=0)
check('Play with a joint off: refused (rumble + message)', a.rr['m'] == '' and any('joints on' in t for t in toasts(cl)) and ds4.last('rumble'))
press(a, b=ds4.R3)
check('Record with a joint off: refused too', a.rr['m'] == '')
a.eng.set_en([1], True)

# ---------------- Record: edge cases ----------------
press(a, b=ds4.R3)
run(a, 1.0)
press(a, b=ds4.R3)
check('a take where nothing moved is not saved', a.recs.keys() == {1} and any('nothing moved' in t for t in toasts(cl)), a.recs)
press(a, b=ds4.R3)
press(a, m=ds4.PS)
check('E-STOP while recording cancels it, nothing is saved', a.rr['m'] == '' and a.recs.keys() == {1} and files() == ['rec1.json'])
arm(a)
ds4.set(frozen=False)
press(a, b=ds4.R3)
ds4.disconnect()
run(a, 0.3)
check('controller lost while recording: cancelled, nothing saved', a.rr['m'] == '' and a.recs.keys() == {1})
ds4.connect()
run(a, 0.2)
arm(a)

# ---------------- couplers are never recorded ----------------
press(a, b=ds4.R3)
press(a, b=ds4.CIRCLE)
a.eng.set_value(1, 1600)
run(a, 0.5)
press(a, b=ds4.CIRCLE)
a.eng.set_value(1, 1400)
run(a, 0.5)
press(a, b=ds4.R3)
o = json.load(open(os.path.join(DATA, 'rec2.json')))
check('couplers are not recorded: only the arm joints are in the file', o['j'] == [1, 2] and a.recs[2][0] == 'Rec 2', o['j'])
cv = [a.ch[i]['v'] for i in range(3, 7)]
asg(a, cl, 'cross', 'p2')
a.eng.set_value(1, 1500)
tr, _ = play(a, b=ds4.CROSS)
check('...and playing it leaves the couplers where they are', [a.ch[i]['v'] for i in range(3, 7)] == cv)
asg(a, cl, 'cross', 'home')

# ---------------- rename, delete, list ----------------
n0 = len(cl.got)
a.m_rec_ren(cl, {'t': 'rec_ren', 'id': 1, 'n': '  Wave and grab  '})
d1 = len(json.load(open(os.path.join(DATA, 'rec1.json')))['d'])
check('rename: saved, trimmed; the play button follows it', a.recs[1][0] == 'Wave and grab' and a.fn_name('p1') == 'Play Wave and grab'
      and json.load(open(os.path.join(DATA, 'rec1.json')))['n'] == 'Wave and grab' and files() == ['rec1.json', 'rec2.json'], files())
check('rename: the path is untouched (same points)', len(json.load(open(os.path.join(DATA, 'rec1.json')))['d']) == d1 == npts * 3)
a.m_rec_ren(cl, {'t': 'rec_ren', 'id': 1, 'n': '   '})
a.m_rec_ren(cl, {'t': 'rec_ren', 'id': 9, 'n': 'x'})
a.m_rec_ren(cl, {'t': 'rec_ren', 'id': 'a', 'n': 'x'})
a.m_rec_ren(cl, {'t': 'rec_ren', 'id': 1, 'n': 'x' * 60})
check('rename: blank / unknown / long handled (long is cut to 24)', a.recs[1][0] == 'x' * 24 and a.recs.keys() == {1, 2})
a.m_rec_ren(cl, {'t': 'rec_ren', 'id': 1, 'n': 'Wave and grab'})
lst = a.rec_msg()
check('list for the page: id, name, bytes, seconds + the flash left', [x[0] for x in lst['l']] == [1, 2] and lst['l'][0][1] == 'Wave and grab'
      and lst['l'][0][2] == os.path.getsize(os.path.join(DATA, 'rec1.json')) and lst['free'] > 0, lst)
a.m_pad_cfg(cl, {'t': 'pad_cfg', 'd': {'bm': dict(a.pad['bm'], circle='p2')}})
check('a recording on a button is accepted in a whole map too', a.pad['bm']['circle'] == 'p2')
a.m_rec_del(cl, {'t': 'rec_del', 'id': 2})
check('delete: file gone, the button that played it is free again, the page is told', a.recs.keys() == {1} and files() == ['rec1.json']
      and 'p2' not in a.pad['bm'].values() and 'circle' not in a.pad['bm'], (files(), a.pad['bm']))
a.m_rec_del(cl, {'t': 'rec_del', 'id': 2})
check('delete of one that does not exist: nothing happens', a.recs.keys() == {1})
a.eng.set_value(1, 1450)
press(a, b=ds4.R3)
a.eng.set_value(1, 1550)
run(a, 0.5)
press(a, b=ds4.R3)
check('numbers go on: the next take after deleting Rec 2 is Rec 2 again (highest + 1)', a.recs.keys() == {1, 2} and a.recs[2][0] == 'Rec 2', a.recs)
asg(a, cl, 'circle', 'p2')
a.m_rec_del(cl, {'t': 'rec_del', 'id': 2})

# ---------------- survives a restart ----------------
a.store.flush()
b = make_app(DATA)
check('recordings and the button for one survive a restart', b.recs.keys() == {1} and b.recs[1][0] == 'Wave and grab' and b.pad['bm']['square'] == 'p1')
check('...their size / length are known without reading them at play time', b.recs[1] == a.recs[1], (b.recs, a.recs))
os.remove(os.path.join(DATA, 'rec1.json'))
with open(os.path.join(DATA, 'rec7.json.tmp'), 'w') as f:
    f.write('{"half')
c = make_app(DATA)
check('a recording whose file is gone is dropped (with its button); a half-written .tmp is cleaned up', c.recs == {}
      and 'square' not in c.pad['bm'] and not os.path.exists(os.path.join(DATA, 'rec7.json.tmp')))
open(os.path.join(DATA, 'rec3.json'), 'w').write('not json')
open(os.path.join(DATA, 'rec4.json'), 'w').write(json.dumps({'n': 'x', 'j': [1], 'd': [1, 2, 3]}))
d = make_app(DATA)
check('damaged files are ignored, not a crash', d.recs == {})
os.remove(os.path.join(DATA, 'rec3.json'))
os.remove(os.path.join(DATA, 'rec4.json'))

# ---------------- 20 recordings, each its own path, RAM flat ----------------
cl = Cl()
DATA = DATA + '2'
a = start(DATA, cl)
lift, grip = a.ch[1], a.ch[2]
paths = {}
for k in range(1, 21):
    p = [(1320 + 20 * k, 1010 + 30 * k), (1400 + 5 * k, 1200 + 10 * k), (1880 - 15 * k, 1030 + 35 * (21 - k) // 2), (1500 + k, 1700 - 20 * k)]
    paths[k] = p
    rec_poses(a, p)
check('20 recordings: Rec 1 .. Rec 20, 20 files', sorted(a.recs) == list(range(1, 21)) and [a.recs[i][0] for i in range(1, 21)] == ['Rec %d' % i for i in range(1, 21)]
      and len(files()) == 20, (sorted(a.recs), len(files())))
sizes = [a.recs[k][1] for k in range(1, 21)]
check('...each small (%d..%d bytes)' % (min(sizes), max(sizes)), max(sizes) < 600, sizes)
check('...and the app holds only their names, sizes, lengths (no points)', all(len(v) == 3 for v in a.recs.values()))
bad = []
bad = []
for k in range(1, 21):
    ds4.LOG[:] = []
    asg(a, cl, 'square', 'p%d' % k)
    tr, _ = play(a, b=ds4.SQUARE)
    p = paths[k]
    # pose i is set 0.5 s * (2i - 1) after the start and held for 0.5 s: look in the middle of each hold
    got = [at(tr, 1000 * i - 250) for i in range(1, 4)]
    want = [p[i] for i in range(1, 4)]
    if not all(abs(g[0] - w[0]) < 3 and abs(g[1] - w[1]) < 3 for g, w in zip(got, want)):
        bad.append((k, got, want))
    first = tr[0][1:]
    if abs(first[0] - p[0][0]) > 3 or abs(first[1] - p[0][1]) > 3:
        bad.append((k, 'start', first, p[0]))
check('20 recordings: each one replays its own path (start + poses 1-3)', not bad, bad[:2])
check('...and the recorder holds nothing of any recording afterwards', not any(k in a.rr for k in ('t', 'v', 'j')))

# free RAM flat: a big recording (300 points, the worst kind: ~4 KB of points in RAM while it plays) replayed again and
# again must not keep a single byte of them. (The simulator's own file handling adds ~100 bytes per file opened, so the
# limit is far below what one kept copy of the points would be.)
import math
d, prev = [], [0, 0]
for q in range(300):
    pos = [int(10 * (1500 + 250 * math.sin(q / 20.0))), int(10 * (1450 + 300 * math.cos(q / 30.0)))]
    d += [0 if q == 0 else 5, pos[0] - prev[0], pos[1] - prev[1]]
    prev = pos
a.store.save('rec40', {'n': 'big', 'j': [1, 2], 'd': d})
a.rec_init()
asg(a, cl, 'square', 'p40')
a.srv.clients.remove(cl)                                  # (the test phone keeps every message: not the app's RAM)
tracemalloc.start()
for i in range(40):
    a.log('fill the event log %s' % ('x' * 70))           # (the event log is a ring of 30: make all 30 lines the longest, measured ones)
for _ in range(3):
    play(a, b=ds4.SQUARE)                                 # warm up: caches
gc.collect()
base = tracemalloc.get_traced_memory()[0]
for _ in range(10):
    ds4.LOG[:] = []
    nsamp, secs = (lambda r: (len(r[0]), r[0][-1][0]))(play(a, b=ds4.SQUARE))      # (keep only the numbers, not the trace)
gc.collect()
grown = tracemalloc.get_traced_memory()[0] - base
peak = tracemalloc.get_traced_memory()[1] - base
tracemalloc.stop()
a.srv.clients.append(cl)
check('big recording replayed in full: %d samples, %.1f s' % (nsamp, secs / 1000.0), nsamp > 700 and 14000 < secs < 16000, (nsamp, secs))
check('free RAM flat: Python memory grew %d bytes over 10 replays (one kept copy of the points would be 4000+)' % grown, grown < 1500, grown)
print('     while a 300-point recording plays the app holds %d bytes of it (peak growth %d)' % (300 * 3 * 4, peak))
a.m_rec_del(cl, {'t': 'rec_del', 'id': 40})

# ---------------- low flash ----------------
before = {f: open(os.path.join(DATA, f), 'rb').read() for f in files()}
names = {k: list(v) for k, v in a.recs.items()}
a.rec_free = lambda: recmod.RESERVE + 100
ds4.LOG[:] = []
n0 = len(cl.got)
press(a, b=ds4.R3)
check('low flash: a new recording is refused at once (rumble + message)', a.rr['m'] == '' and (500, 120) in rumbles()
      and any('flash' in t for t in toasts(cl)), (a.rr['m'], rumbles(), toasts(cl)[-2:]))
a.rec_free = lambda: 1 << 30
press(a, b=ds4.R3)
a.eng.set_value(1, 1700)
run(a, 0.6)
a.eng.set_value(1, 1400)
run(a, 0.6)
a.rec_free = lambda: recmod.RESERVE + 100                 # ...and space runs out while recording
ds4.LOG[:] = []
press(a, b=ds4.R3)
check('low flash while recording: it is not saved (rumble + message), nothing half-written', a.rr['m'] == '' and 21 not in a.recs
      and (500, 120) in rumbles() and any('NOT saved' in t for t in toasts(cl)) and len(files()) == 20, (files()[-2:], rumbles()))
after = {f: open(os.path.join(DATA, f), 'rb').read() for f in files()}
check('low flash: the old recordings are byte for byte untouched', after == before and {k: list(v) for k, v in a.recs.items()} == names)
a.rec_free = lambda: 1 << 30
a.eng.set_value(1, 1500)
press(a, b=ds4.R3)
a.eng.set_value(1, 1600)
run(a, 0.5)
press(a, b=ds4.R3)
check('...and with space again a new one is saved as Rec 21', 21 in a.recs and len(files()) == 21)
real = recmod.free_bytes(DATA)
check('the real free-space check reads the flash in bytes (%d)' % real, isinstance(real, int) and real > 0)

# a failed write (flash error) keeps everything
orig_save = a.store.save
def boom(name, obj):
    raise OSError('flash full')
a.store.save = boom
press(a, b=ds4.R3)
a.eng.set_value(1, 1300)
run(a, 0.5)
press(a, b=ds4.R3)
a.store.save = orig_save
check('a failed write: message, nothing changed', 22 not in a.recs and len(files()) == 21 and any('Could not save' in t for t in toasts(cl)))

# ---------------- caps ----------------
recmod.MAX_PTS = 12
ds4.LOG[:] = []
press(a, b=ds4.R3)
for i in range(60):
    a.eng.set_value(1, 1400 + 8 * (i % 2) * 20 + i)
    run(a, 0.12)
    if not a.rr['m']:
        break
check('length cap: a take ends by itself with a long strong rumble and is saved', a.rr['m'] == '' and 22 in a.recs and (500, 255) in rumbles()
      and any('length limit' in t for t in toasts(cl)), (a.rr['m'], rumbles()))
check('...at about the cap (12 points)', 10 <= len(json.load(open(os.path.join(DATA, 'rec22.json')))['d']) // 3 <= 14)
recmod.MAX_PTS = 400
recmod.MAX_MS = 2000
press(a, b=ds4.R3)
a.eng.set_value(1, 1400)
run(a, 0.5)
a.eng.set_value(1, 1450)
run(a, 2.0)
check('time cap: the same, by length of time', a.rr['m'] == '' and 23 in a.recs and any('length limit' in t for t in toasts(cl)))
recmod.MAX_MS = 300000

# ---------------- playback goes through the limits ----------------
a.store.save('rec30', {'n': 'wild', 'j': [1, 2], 'd': [0, 15000, 15000, 100, 40000, 40000, 100, -80000, -80000, 100, 0, 0]})
a.rec_init()
a.recs[30] = ['wild', 0, 3.0]
asg(a, cl, 'square', 'p30')
hi, lo = [], []
ds4.set(b=ds4.SQUARE)
run(a, 0.04)
ds4.set(b=0)
for _ in range(400):
    run(a, 0.02)
    hi.append(lift['v'])
    lo.append(grip['v'])
    if not a.rr['m']:
        break
check('playback uses the normal limits: values far outside never get through', max(hi) <= lift['mx'] and min(hi) >= lift['mn']
      and max(lo) <= grip['mx'] and min(lo) >= grip['mn'] and max(hi) == lift['mx'], (max(hi), min(hi), max(lo), min(lo)))
check('...and every real pulse is inside min..max', all(lift['mn'] <= a.eng.phys(1, x) <= lift['mx'] for x in hi))

print()
print('%d failure(s)' % len(fails))
raise SystemExit(1 if fails else 0)
