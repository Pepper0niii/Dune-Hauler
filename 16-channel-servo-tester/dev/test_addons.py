"""Add-on tests: the Project Clamp add-on seeds its profile once, serves its page, and deletes cleanly.
Runs on a COPY of src/www so the real files are never touched."""
import os, sys, json, shutil, asyncio, urllib.request, urllib.error
HERE = os.path.dirname(os.path.abspath(__file__))
SRC = os.path.join(HERE, '..', 'src')
sys.path.insert(0, SRC)
sys.path.insert(0, HERE)
import app as appmod
from sim import SimHw
import websockets

PORT = 8098
DATA = os.path.join(HERE, 'testdata_addons')
WWW = os.path.join(HERE, 'testwww_addons')
fails = []


def check(name, cond, extra=''):
    print(('PASS ' if cond else 'FAIL ') + name + (' ' + str(extra) if not cond else ''))
    if not cond:
        fails.append(name)


async def recv_until(ws, t, timeout=3):
    end = asyncio.get_event_loop().time() + timeout
    while True:
        m = json.loads(await asyncio.wait_for(ws.recv(), max(0.05, end - asyncio.get_event_loop().time())))
        if m['t'] == t:
            return m


def _get(path):
    try:
        with urllib.request.urlopen('http://127.0.0.1:%d%s' % (PORT, path), timeout=3) as r:
            return r.status, r.read()
    except urllib.error.HTTPError as e:
        return e.code, e.read()


async def get(path):
    return await asyncio.to_thread(_get, path)


def make_app():
    return appmod.App(SimHw(), DATA, WWW, port=PORT, captive=False)


async def main():
    for d in (DATA, WWW):
        shutil.rmtree(d, ignore_errors=True)
    shutil.copytree(os.path.join(SRC, 'www'), WWW)
    a = make_app()
    PN = 'Project Clamp v18'
    check('profile seeded on first scan', PN in a.profiles)
    prof = a.profiles[PN]
    check('profile has 16 channel entries', len(prof['ch']) == 16)
    check('lift/grip/swivel names', [c.get('n') for c in prof['ch'][:3]] == ['Swivel (design A)', 'Lift (arm)', 'Grip (claws)'])
    # every limit is in the firmware's range: lift -31..29 deg and 7.407 us/deg
    k = 2000 / 270
    check('lift limits = firmware -31..+29', abs(prof['ch'][1]['mn'] - (1500 - 31 * k)) < 0.1 and abs(prof['ch'][1]['mx'] - (1500 + 29 * k)) < 0.1, prof['ch'][1])
    check('grip open end = silicone phi -12', abs(prof['ch'][2]['mn'] - (1500 - 12 * k)) < 0.1, prof['ch'][2])
    check('add-on listed', 'clamp' in a.addons and a.lists()['addons'][0]['id'] == 'clamp')
    task = asyncio.create_task(a.main())
    for _ in range(200):          # wait until the server accepts connections (start-up time varies)
        try:
            _r, _w = await asyncio.open_connection('127.0.0.1', PORT)
            _w.close()
            break
        except OSError:
            await asyncio.sleep(0.05)
    await asyncio.sleep(0.2)
    st, body = await get('/a/clamp')
    check('page served', st == 200 and b'Project Clamp v18' in body, st)
    st, _ = await get('/a/..%2f..')
    check('bad id rejected', st == 404, st)
    async with websockets.connect('ws://127.0.0.1:%d/ws' % PORT) as ws:
        await recv_until(ws, 'full')
        lists = await recv_until(ws, 'lists')
        check('lists carry the add-on', [x['id'] for x in lists['addons']] == ['clamp'])
        # load the profile: channels take its limits
        await ws.send(json.dumps({'t': 'prof_load', 'name': PN}))
        full = await recv_until(ws, 'full')
        check('profile loads into channels', full['c'][1]['n'] == 'Lift (arm)' and full['c'][1]['mn'] == 1270.4, full['c'][1])
        check('other channels reset to defaults', full['c'][5]['n'] == '' and full['c'][5]['mn'] == 500)
        # delete the profile by hand: the add-on must NOT re-seed it on a later boot
        await ws.send(json.dumps({'t': 'prof_del', 'name': PN}))
        await recv_until(ws, 'lists')
        check('profile deleted by hand', PN not in a.profiles)
    a.store.flush()
    a2 = make_app()
    check('hand-deleted profile does not come back at reboot', PN not in a2.profiles)
    # now delete the add-on itself
    async with websockets.connect('ws://127.0.0.1:%d/ws' % PORT) as ws:
        await recv_until(ws, 'full')
        await recv_until(ws, 'lists')
        # put the profile back so we can check the add-on delete removes it
        a.profiles[PN] = prof
        await ws.send(json.dumps({'t': 'addon_del', 'id': 'clamp'}))
        lists = await recv_until(ws, 'lists')
        check('add-on gone from lists', lists['addons'] == [], lists['addons'])
        check('its profile is gone too', PN not in lists['profs'])
    check('folder removed from flash', not os.path.exists(os.path.join(WWW, 'addons', 'clamp')))
    st, _ = await get('/a/clamp')
    check('page now 404', st == 404, st)
    st, body = await get('/')
    check('main app still serves after delete', st == 200 and b'16 Channel Servo Tester' in body, st)
    a3 = make_app()
    check('no add-on, no profile after reboot', not a3.addons and PN not in a3.profiles)
    # redeploying the folder brings it back (as the deploy script would)
    shutil.copytree(os.path.join(SRC, 'www', 'addons'), os.path.join(WWW, 'addons'), dirs_exist_ok=True)
    a4 = make_app()
    check('redeploy restores add-on + profile', 'clamp' in a4.addons and PN in a4.profiles)
    task.cancel()
    for d in (DATA, WWW):
        shutil.rmtree(d, ignore_errors=True)
    print('\n%d failure(s)' % len(fails))
    sys.exit(1 if fails else 0)


asyncio.run(main())
