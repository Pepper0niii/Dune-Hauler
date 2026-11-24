# Runs ON the ESP32 (via: mpremote connect COMx run dev/board_check.py). Checks that the app code compiles under
# MicroPython and that the add-on scan / profile seeding work against the real flash file system.
import gc, os, sys

print('micropython', sys.version)
import app


class Hw:
    def i2c(self, *a):
        return None

    def oe(self, *a):
        pass

    def wifi(self, *a):
        pass

    def mem(self):
        return gc.mem_free()

    def reboot(self):
        pass


gc.collect()
before = gc.mem_free()
a = app.App(Hw(), '/data', '/www')
gc.collect()
print('addons  :', sorted(a.addons))
print('profiles:', sorted(a.profiles))
print('seeded  :', a.seeded)
print('free RAM: %d KB before, %d KB after' % (before // 1024, gc.mem_free() // 1024))
print('RAM bytes: %d before, %d after the App is built (cold boot)' % (before, gc.mem_free()))
print('flash   : %d KB free' % a.store.free_kb())
print('version :', app.VERSION)
ok = 'clamp' in a.addons and 'Project Clamp v19' in a.profiles

# v2 limits on the real flash: one channel is changed, checked, then put back exactly as it was.
import json, limits


class Phone:
    def __init__(self):
        self.got = []
        self.alive = True

    def send(self, m):
        self.got.append(m)


def lim(i, d):
    p = Phone()
    a.m_lim(p, {'t': 'lim', 'i': i, 'd': d})
    return p.got[-1]


def flash(i):
    with open('/data/channels.json') as f:
        c = json.load(f)[i]
    return [c['mn'], c['c'], c['mx']]


I = 15
orig = dict(a.ch[I])
r = lim(I, {'mn': 1000, 'c': 1500, 'mx': 2000})
t1 = r['ok'] and flash(I) == [1000, 1500, 2000]
r = lim(I, {'mx': 1500})
t2 = r['ok'] and [a.ch[I]['mn'], a.ch[I]['c'], a.ch[I]['mx']] == [1000, 1500, 1500] and flash(I) == [1000, 1500, 1500]
bad = [lim(I, d) for d in ({'mn': 1500}, {'mx': 'abc'}, {'mx': ''}, {'mx': 9999}, {'mn': -5}, {'mx': 1500.5}, {'c': 1600})]
t3 = all(not x['ok'] and x['e'] for x in bad) and flash(I) == [1000, 1500, 1500]
t4 = limits.to_int('1500') == 1500 and limits.to_int('15.5') is None and limits.to_int(True) is None
a.ch[I].clear()
a.ch[I].update(orig)
a.store.save('channels', a.ch)
t5 = flash(I) == [orig['mn'], orig['c'], orig['mx']]
print('limits  : set=%s max-alone=%s invalid-rejected=%s int-parse=%s restored=%s' % (t1, t2, t3, t4, t5))
print('example : %s' % bad[0]['e'])
ok = ok and t1 and t2 and t3 and t4 and t5

# v4.0: one typical recording (lift + grip, 14 poses over about 8 s) is made through the app's own save code on the real
# flash, its size and the flash left are printed in bytes, then it is deleted again. Nothing else in /data is touched.
import time
from array import array

N = 99
t_end = 8000
rr = a.rr
rr.update(m='rec', n=N, name='Rec check', j=[1, 2], t0=time.ticks_ms() - t_end, tl=0, t=array('i'), v=array('i'))
for k in range(14):
    rr['t'].append(k * 600)
    rr['v'].extend(array('i', [15000 + (k * 311) % 4000 - 1500, 15000 + (k * 457) % 5000 - 2500]))
rr['tl'] = 13 * 600
a.ch[1]['v'], a.ch[2]['v'] = rr['v'][-2] / 10, rr['v'][-1] / 10
gc.collect()
sv = os.statvfs('/data')
free0 = sv[0] * sv[3]
a.rec_save(time.ticks_ms())
t6 = N in a.recs
size = a.recs[N][1] if t6 else -1
sv = os.statvfs('/data')
print('recording: %d points, %d bytes on flash, flash left %d bytes (was %d)' % (14, size, sv[0] * sv[3], free0))
gc.collect()
ram1 = gc.mem_free()
p = Phone()
a.m_rec_del(p, {'t': 'rec_del', 'id': N})
t7 = N not in a.recs and ('rec%d.json' % N) not in os.listdir('/data')
print('rec     : saved=%s deleted=%s RAM now %d bytes' % (t6, t7, gc.mem_free()))
ok = ok and t6 and t7
gc.collect()
print('free RAM: %d KB at the end' % (gc.mem_free() // 1024))
print('RESULT  :', 'OK' if ok else 'PROBLEM')
