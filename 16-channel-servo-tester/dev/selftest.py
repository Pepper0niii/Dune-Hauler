"""End-to-end self test: real firmware code + fake PCA9685 + real WebSocket client."""
import os, sys, json, shutil, asyncio, urllib.request
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '..', 'src'))
sys.path.insert(0, HERE)
import app as appmod
from sim import FakeI2C, SimHw
import websockets

PORT = 8099
DATA = os.path.join(HERE, 'testdata')
fails = []


def check(name, cond, extra=''):
    print(('PASS ' if cond else 'FAIL ') + name + (' ' + str(extra) if not cond else ''))
    if not cond:
        fails.append(name)


_parts = [None] * 16


async def recv_until(ws, t, timeout=3):
    end = asyncio.get_event_loop().time() + timeout
    while True:
        m = json.loads(await asyncio.wait_for(ws.recv(), max(0.05, end - asyncio.get_event_loop().time())))
        if m['t'] == 'cpart':               # the 16 channels travel in four pieces: put them back together
            _parts[m['o']:m['o'] + 4] = m['c']
            if m['o'] != 12:
                continue
            m = {'t': 'chs', 'c': list(_parts)}
        elif m['t'] == 'full':
            m['c'] = list(_parts)
        if m['t'] == t:
            return m


async def settle(n=0.12):
    await asyncio.sleep(n)


async def wait_port(port, timeout=10.0):
    """Wait until the server accepts connections (start-up time varies; a fixed sleep made this test flaky)."""
    end = asyncio.get_event_loop().time() + timeout
    while True:
        try:
            _, w = await asyncio.open_connection('127.0.0.1', port)
            w.close()
            return
        except OSError:
            if asyncio.get_event_loop().time() > end:
                raise
            await asyncio.sleep(0.05)


def make_app():
    hw = SimHw()
    return appmod.App(hw, DATA, os.path.join(HERE, '..', 'src', 'www'), port=PORT, captive=False), hw


async def main():
    shutil.rmtree(DATA, ignore_errors=True)
    a, hw = make_app()
    task = asyncio.create_task(a.main())
    await wait_port(PORT)
    await settle(0.3)
    bus = hw.bus
    async with websockets.connect('ws://127.0.0.1:%d/ws' % PORT) as ws:
        full = await recv_until(ws, 'full')
        check('full state has 16 channels', len(full['c']) == 16)
        check('driver detected', full['drv']['ok'] is True)
        check('prescale 121 for 50 Hz', full['drv']['ps'] == 121, full['drv'])
        check('chip prescale register written', bus.regs[0xFE] == 121, bus.regs[0xFE])
        check('MODE1 auto-increment on', bus.regs[0] & 0x20, bus.regs[0])

        async def tx(o):
            await ws.send(json.dumps(o))
            await settle()

        # servo output
        await tx({'t': 'en', 'ids': [0], 'on': True})
        await tx({'t': 'set', 'i': 0, 'v': 1500})
        on, off = bus.pwm(0)
        check('1500us -> 307 counts', (on, off) == (0, 307), (on, off))
        await tx({'t': 'set', 'i': 0, 'v': 5000})
        check('value clamped to max 2500', bus.pwm(0)[1] == 512, bus.pwm(0))
        await tx({'t': 'lim', 'i': 0, 'd': {'mn': 1000, 'mx': 2000}})
        await tx({'t': 'set', 'i': 0, 'v': 0})
        check('custom min limit enforced (1000us=205)', bus.pwm(0)[1] == 205, bus.pwm(0))
        await tx({'t': 'cfg', 'i': 0, 'd': {'rv': True}})
        await tx({'t': 'set', 'i': 0, 'v': 1000})
        check('reverse flips to 2000us (410)', bus.pwm(0)[1] == 410, bus.pwm(0))
        await tx({'t': 'cfg', 'i': 0, 'd': {'rv': False, 'tr': 50}})
        await tx({'t': 'set', 'i': 0, 'v': 1500})
        check('trim +50us (1550us=318)', bus.pwm(0)[1] == 318, bus.pwm(0))
        await tx({'t': 'en', 'ids': [0], 'on': False})
        check('disabled channel is full-off', bus.pwm(0) == (0, 0x1000), bus.pwm(0))

        # sync groups
        await tx({'t': 'cfgm', 'ids': [1, 2], 'd': {'g': 1}})
        await tx({'t': 'en', 'ids': [1], 'on': True})
        check('enabling one enables the whole group', a.ch[2]['en'] is True)
        await tx({'t': 'set', 'i': 1, 'v': 1500})
        check('group follows (ch2=1500)', abs(a.ch[2]['v'] - 1500) < 1, a.ch[2]['v'])
        await tx({'t': 'cfg', 'i': 2, 'd': {'gi': True}})
        await tx({'t': 'set', 'i': 1, 'v': 1000})
        check('mirrored member goes opposite (2000)', abs(a.ch[2]['v'] - 2000) < 1, a.ch[2]['v'])
        await tx({'t': 'lim', 'i': 2, 'd': {'mn': 1000, 'mx': 2000}})
        await tx({'t': 'cfg', 'i': 2, 'd': {'gi': False}})
        await tx({'t': 'set', 'i': 1, 'v': 1000})
        check('different limits stay proportional (ch2=1250)', abs(a.ch[2]['v'] - 1250) < 1, a.ch[2]['v'])

        # modes
        await tx({'t': 'cfg', 'i': 3, 'd': {'m': 'pwm'}})
        await tx({'t': 'en', 'ids': [3], 'on': True})
        await tx({'t': 'set', 'i': 3, 'v': 50})
        check('pwm 50% -> 2048', bus.pwm(3) == (0, 2048), bus.pwm(3))
        await tx({'t': 'set', 'i': 3, 'v': 100})
        check('pwm 100% -> full on', bus.pwm(3)[0] & 0x1000, bus.pwm(3))
        await tx({'t': 'cfg', 'i': 4, 'd': {'m': 'dig'}})
        await tx({'t': 'en', 'ids': [4], 'on': True})
        await tx({'t': 'set', 'i': 4, 'v': 1})
        check('digital on -> full on', bus.pwm(4)[0] & 0x1000, bus.pwm(4))
        await tx({'t': 'cfg', 'i': 5, 'd': {'m': 'servo', 'ph': 1000}})
        await tx({'t': 'en', 'ids': [5], 'on': True})
        await tx({'t': 'set', 'i': 5, 'v': 1500})
        check('phase delay shifts on/off (1000/1307)', bus.pwm(5) == (1000, 1307), bus.pwm(5))

        # master / estop
        await tx({'t': 'master', 'on': False})
        check('master off -> all outputs off', all(bus.pwm(i) == (0, 0x1000) for i in range(16)))
        await tx({'t': 'master', 'on': True})
        check('master on restores outputs', bus.pwm(3) != (0, 0x1000))
        await tx({'t': 'estop'})
        check('e-stop disables all channels', not any(c['en'] for c in a.ch))
        check('e-stop outputs off', all(bus.pwm(i) == (0, 0x1000) for i in range(16)))

        # frequency
        await tx({'t': 'drv', 'd': {'freq': 333}})
        check('333 Hz prescale 17', bus.regs[0xFE] == 17, bus.regs[0xFE])
        await tx({'t': 'en', 'ids': [0], 'on': True})
        await tx({'t': 'set', 'i': 0, 'v': 1500})
        check('1550us (with trim) at 333Hz ~ 2153 counts', abs(bus.pwm(0)[1] - 2153) <= 1, bus.pwm(0))
        await tx({'t': 'drv', 'd': {'freq': 50}})
        await tx({'t': 'drv', 'd': {'outdrv': False, 'invrt': True}})
        check('MODE2 open-drain+invert', bus.regs[1] & 0x14 == 0x10, bus.regs[1])
        await tx({'t': 'sleep', 'on': True})
        check('sleep bit set', bus.regs[0] & 0x10, bus.regs[0])
        await tx({'t': 'sleep', 'on': False})
        check('sleep bit cleared', not bus.regs[0] & 0x10, bus.regs[0])

        # slew + sweep
        await tx({'t': 'cfg', 'i': 6, 'd': {'tt': 1}})
        await tx({'t': 'en', 'ids': [6], 'on': True})
        await tx({'t': 'set', 'i': 6, 'v': 500})
        await settle(0.1)
        await tx({'t': 'set', 'i': 6, 'v': 2500})
        await settle(0.3)
        check('travel time slews (mid-way)', 600 < a.eng.cur[6] < 2400, a.eng.cur[6])   # moving, but has not jumped to the 2500 target
        await tx({'t': 'sweep', 'ids': [7, 8], 'on': True, 'd': {'swp': 2, 'swf': 'tri'}, 'stag': 0.5})
        await tx({'t': 'en', 'ids': [7, 8], 'on': True})
        await settle(0.5)
        check('sweep starts, phases staggered', a.ch[7]['sw'] and a.ch[8]['swph'] == 0.5, a.ch[8])
        await tx({'t': 'sweep', 'ids': [7, 8], 'on': False})

        # scenes / sequences / profiles / presets
        await tx({'t': 'set', 'i': 0, 'v': 1800})
        await tx({'t': 'scene_save', 'name': 'Pose A', 'ids': [0, 1]})
        check('scene saved with 2 channels', sorted(int(k) for k in a.scenes.get('Pose A', {})) == [0, 1], a.scenes)
        await tx({'t': 'set', 'i': 0, 'v': 900})
        await tx({'t': 'scene_load', 'name': 'Pose A', 'tr': 0})
        check('scene load restores value', abs(a.ch[0]['v'] - 1800) < 1, a.ch[0]['v'])
        await tx({'t': 'seq_save', 'name': 'Demo', 'steps': [{'s': 'Pose A', 't': 0, 'h': 0.1}], 'loop': False})
        await tx({'t': 'seq_play', 'name': 'Demo'})
        await settle(0.3)
        check('sequence ran and finished', a.seq['playing'] is False and 'Demo' in a.seqs)
        await tx({'t': 'prof_save', 'name': 'Prof1'})
        await tx({'t': 'cfg', 'i': 9, 'd': {'n': 'Changed'}})
        await tx({'t': 'lim', 'i': 9, 'd': {'mn': 700}})
        await tx({'t': 'prof_load', 'name': 'Prof1'})
        check('profile load restores channel config', a.ch[9]['n'] == '' and a.ch[9]['mn'] == 500, a.ch[9])
        await tx({'t': 'prof_boot', 'name': 'Prof1'})
        check('boot profile set', a.s['boot'] == 'profile' and a.s['bootp'] == 'Prof1')
        await tx({'t': 'preset_apply', 'name': 'Micro servo SG90 / MG90S', 'ids': [10]})
        check('builtin preset applied', a.ch[10]['mx'] == 2400 and a.ch[10]['pr'].startswith('Micro'), a.ch[10])
        await tx({'t': 'preset_save', 'name': 'Mine', 'i': 10})
        check('user preset saved', 'Mine' in a.presets)
        await tx({'t': 'prof_del', 'name': 'Prof1'})
        check('profile deleted + boot reset', 'Prof1' not in a.profiles and a.s['boot'] == 'off')
        await tx({'t': 'scene_del', 'name': 'Pose A'})
        check('scene deleted', 'Pose A' not in a.scenes)
        await tx({'t': 'scan'})
        sc = await recv_until(ws, 'scan')
        check('i2c scan returns devices', 0x40 in sc['a'])
        await tx({'t': 'set', 'i': 11, 'v': 1234})
        await tx({'t': 'cfg', 'i': 11, 'd': {'n': 'Persist me'}})

    # HTTP routes
    loop = asyncio.get_event_loop()
    get = lambda p, h={}: loop.run_in_executor(None, lambda: urllib.request.urlopen(urllib.request.Request('http://127.0.0.1:%d%s' % (PORT, p), headers=h)).read())
    html = await get('/')
    check('index.html served', b'16 Channel Servo Tester' in html and len(html) > 20000, len(html))
    exp = json.loads(await get('/api/export'))
    check('export has all sections', all(k in exp for k in ('settings', 'channels', 'profiles', 'scenes', 'seqs', 'presets')), list(exp))
    check('export contains saved name', exp['channels'][11]['n'] == 'Persist me')

    # persistence across "reboot"
    await asyncio.sleep(2.0)   # debounce flush
    task.cancel()
    a.srv.srv.close()
    await asyncio.sleep(0.2)
    a2, hw2 = make_app()
    check('channel name persisted in flash', a2.ch[11]['n'] == 'Persist me', a2.ch[11]['n'])
    check('channel value persisted', abs(a2.ch[11]['v'] - 1234) < 1, a2.ch[11]['v'])
    check('user preset persisted', 'Mine' in a2.presets)
    check('default boot is all-off', not any(c['en'] for c in a2.ch))
    print('\n%d failure(s)' % len(fails))
    os._exit(1 if fails else 0)


asyncio.run(main())
