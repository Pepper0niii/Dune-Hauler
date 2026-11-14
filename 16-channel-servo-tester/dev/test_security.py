"""v2 security: first-setup password lock, password rules, max 3 phones, rate limit, input checks, E-STOP always."""
import os, sys, json, shutil, asyncio
HERE = os.path.dirname(os.path.abspath(__file__))
SRC = os.path.join(HERE, '..', 'src')
sys.path.insert(0, SRC)
sys.path.insert(0, HERE)
import app as appmod
import pad
pad.ds4 = None      # the 3-phone limit without Bluetooth; test_pad.py checks the 2-phone limit with it
from sim import SimHw
import websockets

PORT = 8141
DATA = os.path.join(HERE, 'testdata_sec')
WWW = os.path.join(SRC, 'www')
URL = 'ws://127.0.0.1:%d/ws' % PORT
fails = []


def check(name, cond, extra=''):
    print(('PASS ' if cond else 'FAIL ') + name + (' ' + str(extra) if not cond else ''))
    if not cond:
        fails.append(name)


class LockHw(SimHw):
    locked = True               # behave like the real board: the first-setup lock is active
    reboots = 0

    def wifi(self, s, ssid):
        pass

    def reboot(self):
        self.reboots += 1


async def get(path):
    r, w = await asyncio.open_connection('127.0.0.1', PORT)
    w.write(('GET %s HTTP/1.1\r\nHost: 192.168.4.1\r\n\r\n' % path).encode())
    await w.drain()
    data = await r.read()
    w.close()
    head, _, body = data.partition(b'\r\n\r\n')
    return int(head.split()[1]), body


async def recv_until(ws, t, timeout=3.0):
    end = asyncio.get_event_loop().time() + timeout
    while True:
        m = json.loads(await asyncio.wait_for(ws.recv(), max(0.05, end - asyncio.get_event_loop().time())))
        if m.get('t') == t:
            return m


async def drain(ws, s=0.15):
    try:
        while True:
            await asyncio.wait_for(ws.recv(), s)
    except (asyncio.TimeoutError, Exception):
        pass


async def tx(ws, m, wait=0.12):
    await ws.send(json.dumps(m))
    await asyncio.sleep(wait)


async def main():
    shutil.rmtree(DATA, ignore_errors=True)
    hw = LockHw()
    a = appmod.App(hw, DATA, WWW, port=PORT, captive=False)
    task = asyncio.create_task(a.main())
    for _ in range(200):
        try:
            _r, _w = await asyncio.open_connection('127.0.0.1', PORT)
            _w.close()
            break
        except OSError:
            await asyncio.sleep(0.05)
    await asyncio.sleep(0.2)

    # ---- locked: first setup ----
    check('fresh board is locked', a.locked() and a.s['pwok'] is False)
    st, body = await get('/')
    check('/ serves the setup page while locked', st == 200 and b'First setup' in body, st)
    st, body = await get('/a/clamp')
    check('add-on page also shows setup while locked', st == 200 and b'First setup' in body, st)
    st, _ = await get('/api/export')
    check('backup export refused while locked', st == 403, st)
    async with websockets.connect(URL) as ws:
        await recv_until(ws, 'full')
        await tx(ws, {'t': 'en', 'ids': [0], 'on': True})
        await tx(ws, {'t': 'set', 'i': 0, 'v': 1000})
        check('locked: en and set refused', a.ch[0]['en'] is False and a.ch[0]['v'] == 1500, a.ch[0])
        await tx(ws, {'t': 'master', 'on': False})
        check('locked: master OFF allowed', a.eng.master is False)
        await tx(ws, {'t': 'master', 'on': True})
        check('locked: master ON refused', a.eng.master is False)
        await tx(ws, {'t': 'estop'})
        check('locked: E-STOP works', 'E-STOP' in json.dumps(a.logs), a.logs[-3:])
        for pw, pw2, why in (('short1', 'short1', 'too short'), ('servotester', 'servotester', 'default'),
                             ('abcdefghij', 'abcdefghik', 'mismatch'), ('café-password', 'café-password', 'non-ASCII'),
                             (12345678901, 12345678901, 'not text'), ('x' * 64, 'x' * 64, 'too long')):
            await ws.send(json.dumps({'t': 'setpw', 'pw': pw, 'pw2': pw2}))
            r = await recv_until(ws, 'setpw')
            check('bad password rejected (%s)' % why, r['ok'] is False and r['e'] and a.s['pwok'] is False, r)
        await ws.send(json.dumps({'t': 'setpw', 'pw': 'MyClampPass2026', 'pw2': 'MyClampPass2026'}))
        r = await recv_until(ws, 'setpw')
        check('good password accepted', r['ok'] is True and a.s['pwok'] is True and a.s['pw'] == 'MyClampPass2026', r)
        with open(os.path.join(DATA, 'settings.json')) as f:
            disk = json.load(f)
        check('password + pwok saved to flash at once', disk.get('pwok') is True and disk.get('pw') == 'MyClampPass2026', disk)
        await asyncio.sleep(2.8)
        check('board restarts the Wi-Fi (reboot) after setup', hw.reboots == 1, hw.reboots)

    # ---- unlocked ----
    st, body = await get('/')
    check('/ serves the app after setup', st == 200 and b'First setup' not in body and b'16 Channel Servo Tester' in body, st)
    async with websockets.connect(URL) as ws:
        await recv_until(ws, 'full')
        await tx(ws, {'t': 'master', 'on': True})
        await tx(ws, {'t': 'en', 'ids': [0], 'on': True})
        await tx(ws, {'t': 'set', 'i': 0, 'v': 1000})
        check('unlocked: set works', a.ch[0]['en'] is True and a.ch[0]['v'] == 1000, a.ch[0])
        for bad in ('abc', '1200', None, True, float('nan'), float('inf'), [1]):
            await tx(ws, {'t': 'set', 'i': 0, 'v': bad}, 0.05)
        await asyncio.sleep(0.1)
        check('set with text / NaN / inf / list rejected, value unchanged', a.ch[0]['v'] == 1000, a.ch[0])
        await tx(ws, {'t': 'setp', 'ids': [0], 'p': 'half'})
        check('setp with text rejected', a.ch[0]['v'] == 1000, a.ch[0])
        await tx(ws, {'t': 'set', 'i': 'x', 'v': 1100})
        await tx(ws, {'t': 'set', 'i': 99, 'v': 1100})
        check('bad channel ids change nothing', [c['v'] for c in a.ch[1:]] == [1500] * 15)
        await ws.send('[1, 2, 3]')
        await ws.send(json.dumps({'t': 'x' * 40}))
        await ws.send(json.dumps({'t': 5}))
        await asyncio.sleep(0.1)
        check('non-object / bad type messages ignored, connection alive', ws.state.name == 'OPEN' if hasattr(ws, 'state') else True)
        await tx(ws, {'t': 'drv', 'd': {'pw': 'short'}})
        check('driver tab: short password refused', a.s['pw'] == 'MyClampPass2026', a.s['pw'])
        await tx(ws, {'t': 'drv', 'd': {'pw': 'servotester'}})
        check('driver tab: default password refused', a.s['pw'] == 'MyClampPass2026', a.s['pw'])
        await tx(ws, {'t': 'drv', 'd': {'pwok': False}})
        check('pwok cannot be switched off from the phone', a.s['pwok'] is True)
        await tx(ws, {'t': 'drv', 'd': {'pw': 'AnotherGood123'}})
        check('driver tab: good new password accepted', a.s['pw'] == 'AnotherGood123', a.s['pw'])
        check('no open-network setting any more', 'open' not in a.s)
        await drain(ws)

        # ---- rate limit ----
        n = [0]
        orig = a.m_set

        def counted(cl, m):
            n[0] += 1
            orig(cl, m)
        a.m_set = counted
        await asyncio.sleep(2.2)                     # bucket full again
        for k in range(200):
            await ws.send(json.dumps({'t': 'set', 'i': 0, 'v': 1000 + k % 10}))
        await ws.send(json.dumps({'t': 'estop'}))
        warned = False
        try:
            while True:
                m = json.loads(await asyncio.wait_for(ws.recv(), 0.6))
                if m.get('t') == 'toast' and 'slow down' in m.get('m', ''):
                    warned = True
        except asyncio.TimeoutError:
            pass
        a.m_set = orig
        check('flood of 200 commands is rate limited', 30 <= n[0] <= 120, n[0])
        check('phone told to slow down', warned)
        check('E-STOP still works during a flood', a.ch[0]['en'] is False, a.ch[0])

        # ---- max 3 phones ----
        async with websockets.connect(URL) as ws2, websockets.connect(URL) as ws3:
            await recv_until(ws2, 'full')
            await recv_until(ws3, 'full')
            refused = ''
            try:
                async with websockets.connect(URL) as ws4:
                    await ws4.recv()
            except Exception as e:
                refused = repr(e)
            check('4th phone refused (503)', '503' in refused, refused)
        await asyncio.sleep(0.2)
        async with websockets.connect(URL) as ws5:
            m = await recv_until(ws5, 'full')
            check('a phone can join again once one left', m['t'] == 'full')

    # ---- BOOT-hold recovery ----
    hw.reboots = 0
    a.reset_password()
    await asyncio.sleep(1.3)
    check('BOOT-hold recovery: default password, lock back, reboot', a.s['pw'] == 'servotester' and a.locked() and hw.reboots == 1)
    st, body = await get('/')
    check('setup page is back', st == 200 and b'First setup' in body, st)

    task.cancel()
    await asyncio.sleep(0.1)
    shutil.rmtree(DATA, ignore_errors=True)
    print('\n%d failure(s)' % len(fails))
    sys.exit(1 if fails else 0)


asyncio.run(main())
