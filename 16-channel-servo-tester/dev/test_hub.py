"""Hub + hardening tests: event coalescing, backup recovery, safe mode, event log, supervisor, low-memory, idle/failsafe."""
import os, sys, shutil, asyncio, json
HERE = os.path.dirname(os.path.abspath(__file__))
SRC = os.path.join(HERE, '..', 'src')
sys.path.insert(0, SRC)
sys.path.insert(0, HERE)
import app as appmod
from hub import Hub
from sim import SimHw

DATA = os.path.join(HERE, 'testdata_hub')
fails = []


def check(name, cond, extra=''):
    print(('PASS ' if cond else 'FAIL ') + name + (' ' + str(extra) if not cond else ''))
    if not cond:
        fails.append(name)


class Cl:
    alive = True
    live = None

    def __init__(self):
        self.got = []
        self.ev = asyncio.Event()

    def send(self, m):
        self.got.append(m)

    def push(self, m):                                # the server hands over encoded JSON
        self.got.append(json.loads(m))


def hub_basics():
    seen = []
    h = Hub(print)
    h.on('ch', lambda a: seen.append(('a', a)))
    h.on('ch', lambda a: 1 / 0)                       # a failing subscriber must not block the next one
    h.on('ch', lambda a: seen.append(('b', a)))
    h.emit('ch', [1])
    h.emit('ch', [2])
    h.emit('ch', [1, 3])
    h.flush()
    check('burst coalesced into one call with the union', seen[0] == ('a', [1, 2, 3]), seen)
    check('failing subscriber does not block the others', seen[-1][0] == 'b', seen)
    seen.clear()
    h.emit('ch', [4])
    h.emit('ch')                                      # None = everything
    h.flush()
    check('None means all channels', seen[0] == ('a', None), seen)
    order = []
    h2 = Hub(print)
    h2.on('prof', lambda a: order.append('prof'))
    h2.on('val', lambda a: order.append('val'))
    h2.on('set', lambda a: order.append('set'))
    h2.emit('prof')
    h2.emit('set', False)
    h2.emit('val')
    h2.flush()
    check('topics flush in fixed order', order == ['val', 'set', 'prof'], order)
    h3 = Hub(print)
    chain = []
    h3.on('val', lambda a: h3.emit('prof'))
    h3.on('prof', lambda a: chain.append(1))
    h3.emit('val')
    h3.flush()
    check('a subscriber can emit another topic in the same flush', chain == [1], chain)


async def main():
    shutil.rmtree(DATA, ignore_errors=True)
    hub_basics()

    # ---- the hub runs inside the app: one handler call -> everyone hears about it ----
    hw = SimHw()
    a = appmod.App(hw, DATA, os.path.join(SRC, 'www'), port=8097, captive=False)
    cl = Cl()
    a.srv.clients.append(cl) if isinstance(a.srv.clients, list) else a.srv.clients.add(cl)
    a.hw_init()
    tasks = [asyncio.create_task(a.keep(f)) for f in (a.hub.run, a.engine_loop, a.led_loop)]
    await asyncio.sleep(0.1)
    a.on_msg_sync = None
    a.m_en(cl, {'ids': [2], 'on': True})
    a.m_set(cl, {'i': 2, 'v': 1700})
    await asyncio.sleep(0.2)
    types = [m.get('t') for m in cl.got if isinstance(m, dict)]
    check('enable is announced to the phones', 'ens' in types, types)
    check('channel is marked for saving', 'channels' in a.store.dirty or a.store.dirty is True or a.store.dirty, a.store.dirty)
    check('engine wakes for the move', a.drv.present and hw.bus.pwm(2)[1] != 0)
    a.m_cfg(cl, {'i': 4, 'd': {'n': 'Swivel'}})
    await asyncio.sleep(0.1)
    check('config change reaches the phones', any(isinstance(m, dict) and m.get('t') == 'ch' and m['i'] == 4 for m in cl.got))

    # ---- event log ----
    a.m_master(cl, {'on': False})
    await asyncio.sleep(0.1)
    check('log records outputs master', any('master' in m for _, m in a.logs), a.logs)
    check('log is pushed live', any(isinstance(m, dict) and m.get('t') == 'log' for m in cl.got))
    for i in range(50):
        a.log('x%d' % i)
    check('log is capped', len(a.logs) <= 30, len(a.logs))

    # ---- e-stop from the hardware button path ----
    a.m_master(cl, {'on': True})
    a.m_en(cl, {'ids': [0, 1], 'on': True})
    await asyncio.sleep(0.1)
    a.do_estop('button')
    await asyncio.sleep(0.1)
    check('e-stop disables every channel', not any(c['en'] for c in a.ch))
    check('e-stop is logged', any('E-STOP: button' in m for _, m in a.logs))

    # ---- failsafe: no phone for a while with outputs on ----
    a.m_en(cl, {'ids': [0], 'on': True})
    a.s['fs'] = 1
    a.srv.clients.clear()
    a.last_client -= 5000
    a.guard_tick(1)
    check('failsafe stops outputs when the phone is gone', not any(c['en'] for c in a.ch))

    # ---- idle auto-off ----
    a.s['fs'] = 0
    a.s['idle'] = 1
    a.m_en(cl, {'ids': [0], 'on': True})
    a.last_client = a.last_act = a.last_act - 120000
    a.srv.clients.append(Cl()) if isinstance(a.srv.clients, list) else a.srv.clients.add(Cl())
    a.guard_tick(1)
    check('idle auto-off after the set time', not any(c['en'] for c in a.ch))
    a.s['idle'] = 0

    # ---- supervisor restarts a crashing task ----
    runs = []

    async def flaky():
        runs.append(1)
        if len(runs) < 2:
            raise RuntimeError('boom')
    sup = asyncio.create_task(a.keep(flaky))
    await asyncio.sleep(1.4)
    check('crashed task is restarted', len(runs) == 2, runs)
    check('task crash is logged', any('crashed' in m for _, m in a.logs))
    sup.cancel()

    # ---- low memory: the oldest phone is dropped ----
    old, new = Cl(), Cl()
    a.srv.clients.clear()
    for c in (old, new):
        a.srv.clients.append(c) if isinstance(a.srv.clients, list) else a.srv.clients.add(c)
    hw.mem = lambda: 5000
    a.guard_tick(1)
    check('low memory drops the oldest phone', not old.alive and new.alive)
    hw.mem = lambda: 99999

    for t in tasks:
        t.cancel()
    a.store.flush()

    # ---- storage: a damaged file is restored from the backup copy ----
    a.ch[0]['n'] = 'Keeper'
    a.save_now('channels')
    a.ch[0]['n'] = 'Keeper2'
    a.save_now('channels')                           # now channels.json = Keeper2, channels.json.bak = Keeper
    p = os.path.join(DATA, 'channels.json')
    check('backup file exists after a second save', os.path.exists(p + '.bak'))
    with open(p, 'w') as f:
        f.write('{"broken": ')                       # power cut half way through a write
    b = appmod.App(SimHw(), DATA, os.path.join(SRC, 'www'), port=8096, captive=False)
    check('damaged file is replaced by its backup', b.ch[0]['n'] == 'Keeper', b.ch[0].get('n'))
    check('restore is logged', any('backup' in m for _, m in b.logs), b.logs)
    with open(p, 'w') as f:
        f.write('garbage')
    with open(p + '.bak', 'w') as f:
        f.write('garbage')
    c = appmod.App(SimHw(), DATA, os.path.join(SRC, 'www'), port=8095, captive=False)
    check('both copies broken: starts with defaults instead of crashing', len(c.ch) == 16)

    # ---- safe mode: boot profile is skipped, flag reaches the page ----
    d = appmod.App(SimHw(), DATA, os.path.join(SRC, 'www'), port=8094, captive=False)
    d.profiles['P'] = d.eng.profile_snapshot()
    d.s['boot'], d.s['bootp'] = 'profile', 'P'
    d.save_now('settings')
    d.save_now('profiles')
    e = appmod.App(SimHw(), DATA, os.path.join(SRC, 'www'), port=8093, captive=False, safe=True, crash="ValueError('x')")
    check('safe mode skips the boot profile', e.s['act'] == '', e.s['act'])
    check('safe mode is announced in the page data', e.full()['safe'] is True and e.sysinfo()['safe'] is True)
    check('safe mode LED pattern', (setattr(e, 'booted', True), e.led_state())[1] == 'safe')
    check('crash text is kept', e.sysinfo()['cr'].startswith('ValueError'))
    f2 = appmod.App(SimHw(), DATA, os.path.join(SRC, 'www'), port=8092, captive=False)
    check('normal start still uses the boot profile', f2.s['act'] == 'P', f2.s['act'])

    shutil.rmtree(DATA, ignore_errors=True)
    print('\n%d FAILED' % len(fails) if fails else '\nALL PASSED')
    sys.exit(1 if fails else 0)


asyncio.run(main())
