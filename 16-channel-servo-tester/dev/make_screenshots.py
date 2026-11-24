"""Regenerates the screenshots used in the docs (docs/img/*.png).

Runs the real firmware code against a fake PCA9685 (like sim.py), fills it with demo data, and photographs the web app
with a headless Chrome. Needs:  pip install playwright   and Google Chrome installed (no browser download needed).

    python dev/make_screenshots.py
"""
import os, sys, shutil, asyncio

HERE = os.path.dirname(os.path.abspath(__file__))
SRC = os.path.join(HERE, '..', 'src')
OUT = os.path.abspath(os.path.join(HERE, '..', '..', 'docs', 'img'))
sys.path.insert(0, SRC)
sys.path.insert(0, HERE)
import app as appmod  # noqa: E402
import limits  # noqa: E402
from sim import SimHw  # noqa: E402
from playwright.async_api import async_playwright  # noqa: E402

PORT_MAIN, PORT_CLAMP, PORT_LOCK = 8101, 8102, 8103


def make(port, tag, locked=False):
    data = os.path.join(HERE, 'shotdata_' + tag)
    shutil.rmtree(data, ignore_errors=True)
    hw = SimHw()
    hw.locked = locked
    return appmod.App(hw, data, os.path.join(SRC, 'www'), port=port, captive=False), data


def seed_demo(a):
    e = a.eng
    e.cfg(0, {'n': 'Pan'})
    e.cfg(1, {'n': 'Tilt'})
    limits.set_limits(a.ch[0], {'mn': 600, 'mx': 2400})        # v2: limits change only through limits.set_limits
    limits.set_limits(a.ch[1], {'mn': 800, 'mx': 2200})
    e.cfg(2, {'n': 'Claw left', 'g': 1})
    e.cfg(3, {'n': 'Claw right', 'g': 1, 'gi': True})
    e.cfg(4, {'n': 'LED strip', 'm': 'pwm'})
    e.cfg(5, {'n': 'Relay', 'm': 'dig'})
    e.cfg(6, {'n': 'Sweeper', 'sw': True, 'swp': 3.0})
    for i, v in ((0, 1200), (1, 1650), (4, 40), (5, 1)):
        e.set_value(i, v)
    e.set_value(2, 1800)
    e.set_en([0, 1, 2, 4, 5, 6], True)
    for i in range(7):
        e.cur[i] = float(a.ch[i]['v'])
    a.profiles['Workbench demo'] = e.profile_snapshot()
    a.scenes['Arm up'] = e.snapshot([0, 1, 2, 3])
    e.set_value(1, 1000)
    e.set_value(2, 1200)
    a.scenes['Arm down'] = e.snapshot([0, 1, 2, 3])
    e.set_value(1, 1650)
    e.set_value(2, 1800)
    a.seqs['Wave'] = {'steps': [{'s': 'Arm up', 't': 1.0, 'h': 1.0}, {'s': 'Arm down', 't': 1.5, 'h': 0.5}], 'loop': True}


async def shot(page, name, **kw):
    path = os.path.join(OUT, name)
    await page.screenshot(path=path, **kw)
    print('wrote', name)


async def main():
    os.makedirs(OUT, exist_ok=True)
    a1, d1 = make(PORT_MAIN, 'main')
    seed_demo(a1)
    a2, d2 = make(PORT_CLAMP, 'clamp')
    a3, d3 = make(PORT_LOCK, 'lock', locked=True)
    t1 = asyncio.create_task(a1.main())
    t2 = asyncio.create_task(a2.main())
    t3 = asyncio.create_task(a3.main())
    await asyncio.sleep(0.6)
    async with async_playwright() as p:
        br = await p.chromium.launch(channel='chrome')
        phone = await br.new_context(viewport={'width': 390, 'height': 844}, device_scale_factor=2, is_mobile=True, has_touch=True)
        pg = await phone.new_page()
        await pg.goto('http://127.0.0.1:%d/' % PORT_MAIN)
        await pg.wait_for_selector('.card[data-i="1"]')
        await pg.wait_for_timeout(700)
        await shot(pg, 'app-channels.png')
        await pg.click('.card[data-i="1"] .more')
        await pg.wait_for_timeout(300)
        await pg.evaluate("document.querySelector('.card[data-i=\"1\"] .panel').scrollIntoView({block:'start'})")
        await pg.evaluate("window.scrollBy(0,-90)")
        await pg.wait_for_timeout(200)
        await shot(pg, 'app-channel-settings.png')
        await pg.evaluate("window.scrollTo(0,0)")
        for tab, name in (('sync', 'app-sync.png'), ('scn', 'app-scenes.png'), ('prof', 'app-profiles.png'), ('drv', 'app-driver.png')):
            await pg.click('nav [data-tab="%s"]' % tab)
            await pg.wait_for_timeout(500)
            await shot(pg, name)
        await pg.close()                          # v3: with Bluetooth the board takes 2 phones at a time
        # Clamp v19 add-on: before the profile is loaded, then loaded with both joints on
        pc = await phone.new_page()
        pc.on('dialog', lambda d: asyncio.ensure_future(d.accept()))
        await pc.goto('http://127.0.0.1:%d/a/clamp' % PORT_CLAMP)
        await pc.wait_for_selector('#load')
        await pc.wait_for_timeout(800)
        await shot(pc, 'clamp-first-run.png')
        a2.m_prof_load(None, {'name': 'Project Clamp v19'})
        a2.eng.set_master(True)
        a2.eng.set_en([1, 2], True)
        a2.eng.set_value(1, 1620, False)
        a2.eng.set_value(2, 1460, False)
        a2.hub.emit('full')
        await pc.wait_for_timeout(4500)          # let the "profile loaded" pop-up fade first
        await shot(pc, 'clamp-phone.png')
        await pc.evaluate("window.scrollTo(0, document.body.scrollHeight)")
        await pc.wait_for_timeout(300)
        await shot(pc, 'clamp-phone-controls.png')
        desk = await br.new_context(viewport={'width': 1280, 'height': 800}, device_scale_factor=1.5)
        pd = await desk.new_page()
        await pd.goto('http://127.0.0.1:%d/a/clamp' % PORT_CLAMP)
        await pd.wait_for_timeout(1500)
        await shot(pd, 'clamp-desktop.png')
        await pd.close()
        # guided calibration: started at neutral, nudged up; then with the factory limits unlocked
        a2.eng.set_value(1, a2.ch[1]['c'], False)        # start at home, so calibration is ready at once
        await asyncio.sleep(0.3)
        pk = await phone.new_page()
        await pk.goto('http://127.0.0.1:%d/cal?i=1' % PORT_CLAMP)
        await pk.wait_for_timeout(1000)
        await pk.click('#bStart')
        await pk.wait_for_timeout(1500)
        await pk.evaluate("for(let k=0;k<20;k++)tx({t:'cal_nudge',d:5})")
        await pk.wait_for_timeout(800)
        await shot(pk, 'calibrate.png')
        await pk.click('#bUnl')
        await pk.wait_for_timeout(200)
        await pk.click('#bUnl')
        await pk.wait_for_timeout(800)
        await shot(pk, 'calibrate-unlock.png')
        await pk.evaluate("tx({t:'cal_cancel'})")   # (the button is disabled if the calibration already ended)
        # v3: the PS4 controller page with a (simulated) controller connected
        import ds4
        for old in (pc, pk):                      # the board allows 2 phones at a time with Bluetooth
            await old.close()
        await asyncio.sleep(0.5)
        ds4.connect()
        ds4.set(bat=190)
        await asyncio.sleep(0.6)
        pp = await phone.new_page()
        await pp.goto('http://127.0.0.1:%d/pad' % PORT_CLAMP)
        await pp.wait_for_timeout(4500)          # let the "controller connected" pop-up fade first
        await shot(pp, 'controller.png')
        await pp.evaluate("window.scrollTo(0, 560)")
        await pp.wait_for_timeout(300)
        await shot(pp, 'controller-settings.png')
        # v4.0: the button assignment, the couplers and the recordings (three recordings as the pad would have saved them)
        import json
        for n, name, rows in ((1, 'Rec 1', [[0, 15000, 15000], [100, 3000, 0], [100, 0, 2500], [150, -2500, 0], [50, 0, -2500]]),
                              (2, 'Wave', [[0, 15200, 15000], [60, 1500, 0], [60, -3000, 0], [60, 3000, 0], [60, -1500, 0]]),
                              (3, 'Grab and drop', [[0, 15000, 14000], [80, 0, 3000], [200, 2000, 0], [80, 0, -3000], [150, -2000, 0]])):
            with open(os.path.join(d2, 'rec%d.json' % n), 'w') as f:
                json.dump({'n': name, 'j': [1, 2], 'd': [x for r in rows for x in r]}, f)
        a2.rec_free = lambda: 1228800             # (the simulator has no real flash: show what the board has, about 1.2 MB)
        a2.rec_init()
        a2.rec_changed()
        await pp.wait_for_timeout(600)
        await pp.add_style_tag(content='.stopbar{display:none!important}')      # (the fixed E-STOP bar would cover the cards)
        for sel, name in (('Choose what each button does', 'controller-buttons.png'), ('Its button moves the coupler', 'controller-couplers.png'),
                          ('Press the Record button once', 'controller-recordings.png')):
            card = pp.locator('.card', has_text=sel).last
            await card.scroll_into_view_if_needed()
            await card.screenshot(path=os.path.join(OUT, name))
            print('wrote', name)
        ds4.disconnect()
        # first setup: the password screen of a new board
        pl = await phone.new_page()
        await pl.goto('http://127.0.0.1:%d/' % PORT_LOCK)
        await pl.wait_for_timeout(800)
        await shot(pl, 'setup.png')
        await br.close()
    for t in (t1, t2, t3):
        t.cancel()
    for d in (d1, d2, d3):
        shutil.rmtree(d, ignore_errors=True)


asyncio.run(main())
