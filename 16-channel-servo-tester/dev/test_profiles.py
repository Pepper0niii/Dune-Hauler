"""Profile tests: the board knows which profile is loaded, what was edited since, and can unload it again.
Runs on a COPY of src/www and its own data folder so the real files are never touched."""
import os, sys, json, shutil, asyncio
HERE = os.path.dirname(os.path.abspath(__file__))
SRC = os.path.join(HERE, '..', 'src')
sys.path.insert(0, SRC)
sys.path.insert(0, HERE)
import app as appmod
from sim import SimHw
import websockets

PORT = 8097
DATA = os.path.join(HERE, 'testdata_profiles')
WWW = os.path.join(HERE, 'testwww_profiles')
PN = 'Project Clamp v19'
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


async def drain(ws):
    try:
        while True:
            await asyncio.wait_for(ws.recv(), 0.15)
    except asyncio.TimeoutError:
        pass


async def send(ws, msg, wait='pstat'):
    await drain(ws)
    await ws.send(json.dumps(msg))
    return await recv_until(ws, wait)


def make_app():
    return appmod.App(SimHw(), DATA, WWW, port=PORT, captive=False)


async def main():
    for d in (DATA, WWW):
        shutil.rmtree(d, ignore_errors=True)
    shutil.copytree(os.path.join(SRC, 'www'), WWW)
    a = make_app()
    task = asyncio.create_task(a.main())
    for _ in range(200):
        try:
            _r, _w = await asyncio.open_connection('127.0.0.1', PORT)
            _w.close()
            break
        except OSError:
            await asyncio.sleep(0.05)
    async with websockets.connect('ws://127.0.0.1:%d/ws' % PORT) as ws:
        await recv_until(ws, 'full')
        ps = await recv_until(ws, 'pstat')
        check('hello carries profile status', ps['act'] == '' and ps['mod'] == [] and ps['undo'] is False, ps)

        # the user's own setup before any profile
        await send(ws, {'t': 'cfg', 'i': 5, 'd': {'n': 'My pump'}}, 'ch')
        await send(ws, {'t': 'lim', 'i': 5, 'd': {'mn': 900, 'mx': 2100}}, 'ch')
        await send(ws, {'t': 'cfg', 'i': 6, 'd': {'n': 'Door'}}, 'ch')
        await send(ws, {'t': 'en', 'ids': [5], 'on': True}, 'ens')
        check('own setup in place', a.ch[5]['n'] == 'My pump' and a.ch[5]['en'])

        # saving the setup makes it the active profile, nothing modified yet
        ps = await send(ws, {'t': 'prof_save', 'name': 'Mine'})
        check('save makes profile active', ps['act'] == 'Mine' and ps['mod'] == [] and a.s['act'] == 'Mine', ps)
        ps = await send(ws, {'t': 'lim', 'i': 6, 'd': {'mn': 700}}, 'pstat')
        check('edit is reported as modified channel', ps['mod'] == [6], ps)
        ps = await send(ws, {'t': 'prof_update'})
        check('save changes clears modified', ps['mod'] == [] and a.profiles['Mine']['ch'][6]['mn'] == 700, ps)
        ps = await send(ws, {'t': 'lim', 'i': 6, 'd': {'mn': 650}}, 'pstat')
        ps = await send(ws, {'t': 'prof_revert'})
        check('revert restores the saved values', ps['mod'] == [] and a.ch[6]['mn'] == 700, (ps, a.ch[6]['mn']))
        ps = await send(ws, {'t': 'prof_unload', 'mode': 'keep'})
        check('keep: profile unloaded, channels untouched', ps['act'] == '' and a.ch[5]['n'] == 'My pump' and a.ch[6]['mn'] == 700, ps)

        # loading the Clamp profile on top of the user's setup
        a.ch[5]['en'] = True
        ps = await send(ws, {'t': 'prof_load', 'name': PN})
        check('load sets active profile', ps['act'] == PN and a.s['act'] == PN, ps)
        check('previous setup kept in flash', ps['undo'] is True and a.store.exists('undo'))
        check('outputs all OFF after load', not any(c['en'] for c in a.ch))
        check('profile applied', a.ch[1]['n'] == 'Lift (arm)' and a.ch[5]['n'] == '')
        ps = await send(ws, {'t': 'lim', 'i': 1, 'd': {'mn': 1350}}, 'pstat')
        check('Clamp edit flagged', ps['mod'] == [1], ps)
        ps = await send(ws, {'t': 'drv', 'd': {'freq': 60}}, 'pstat')
        check('driver edit flagged', ps['dm'] is True, ps)
        await ws.send(json.dumps({'t': 'drv', 'd': {'act': 'Hacked'}}))
        await asyncio.sleep(0.3)
        check('clients cannot set the active profile directly', a.s['act'] == PN, a.s['act'])

        # switching to another profile keeps the ORIGINAL undo
        ps = await send(ws, {'t': 'prof_load', 'name': 'Mine'})
        check('switch profile', ps['act'] == 'Mine')
        ps = await send(ws, {'t': 'prof_load', 'name': PN})

        # unload: restore what was there before
        ps = await send(ws, {'t': 'prof_unload', 'mode': 'restore'})
        check('unload restores previous setup', ps['act'] == '' and a.ch[5]['n'] == 'My pump' and a.ch[5]['mn'] == 900, a.ch[5])
        check('undo file removed after unload', not a.store.exists('undo') and ps['undo'] is False)
        check('outputs OFF after unload', not any(c['en'] for c in a.ch))

        # unload to factory defaults
        await send(ws, {'t': 'prof_load', 'name': PN})
        ps = await send(ws, {'t': 'prof_unload', 'mode': 'defaults'})
        check('unload to defaults', ps['act'] == '' and all(c['n'] == '' and c['mn'] == 500 for c in a.ch) and a.s['freq'] == 50.0, a.ch[1])

        # state survives a reboot
        await send(ws, {'t': 'prof_load', 'name': PN})
        a.store.flush()
        a2 = make_app()
        check('active profile survives reboot', a2.s['act'] == PN, a2.s['act'])
        check('status after reboot', a2.prof_status()['act'] == PN and a2.prof_status()['undo'] is True)

        # delete the active profile: no profile loaded any more, channels stay
        await send(ws, {'t': 'prof_del', 'name': PN})
        check('deleting active profile unloads it', a.s['act'] == '' and a.ch[1]['n'] == 'Lift (arm)', a.s['act'])
        check('undo dropped with it', not a.store.exists('undo'))

        # boot profile becomes the active one at power-up
        await send(ws, {'t': 'prof_boot', 'name': 'Mine'})
        await send(ws, {'t': 'prof_unload', 'mode': 'keep'}) if a.s['act'] else None
        a.store.flush()
        a3 = make_app()
        check('boot profile active after power-up', a3.s['act'] == 'Mine' and a3.store.exists('undo'), a3.s['act'])

        # reset all channels without any profile
        ps = await send(ws, {'t': 'reset_ch', 'ids': list(range(16))}, 'chs')
        check('reset all channels', all(c['n'] == '' for c in a.ch))
    task.cancel()
    for d in (DATA, WWW):
        shutil.rmtree(d, ignore_errors=True)
    print('\n%d failure(s)' % len(fails))
    sys.exit(1 if fails else 0)


asyncio.run(main())
