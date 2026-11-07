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
from sim import SimHw  # noqa: E402
from playwright.async_api import async_playwright  # noqa: E402

PORT_MAIN, PORT_CLAMP = 8101, 8102


def make(port, tag):
    data = os.path.join(HERE, 'shotdata_' + tag)
    shutil.rmtree(data, ignore_errors=True)
    return appmod.App(SimHw(), data, os.path.join(SRC, 'www'), port=port, captive=False), data


def seed_demo(a):
    e = a.eng
    e.cfg(0, {'n': 'Pan', 'mn': 600, 'mx': 2400, 'c': 1500})
    e.cfg(1, {'n': 'Tilt', 'mn': 800, 'mx': 2200, 'c': 1500})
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
    t1 = asyncio.create_task(a1.main())
    t2 = asyncio.create_task(a2.main())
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
        # Clamp add-on on a fresh board
        pc = await phone.new_page()
        await pc.goto('http://127.0.0.1:%d/a/clamp' % PORT_CLAMP)
        await pc.wait_for_selector('#bFirst')
        await pc.wait_for_timeout(500)
        await shot(pc, 'clamp-first-run.png')
        await pc.click('#bFirst')
        await pc.wait_for_timeout(600)
        await pc.evaluate("document.querySelector('#viewseg [data-v=both]').click()")
        await pc.evaluate("__clamp.doPick()")
        await pc.wait_for_function("window.__clamp.B.held", timeout=60000)
        await pc.wait_for_function("!window.__clamp.seq.run", timeout=60000)
        await pc.wait_for_timeout(400)
        await shot(pc, 'clamp-phone.png')
        await pc.evaluate("document.querySelector('#mPick').scrollIntoView({block:'center'})")
        await pc.wait_for_timeout(300)
        await shot(pc, 'clamp-phone-controls.png')
        desk = await br.new_context(viewport={'width': 1280, 'height': 800}, device_scale_factor=1.5)
        pd = await desk.new_page()
        await pd.goto('http://127.0.0.1:%d/a/clamp' % PORT_CLAMP)
        await pd.wait_for_selector('#slArm')
        await pd.evaluate("__clamp.doReady()")
        await pd.wait_for_function("!window.__clamp.seq.run", timeout=60000)
        await pd.wait_for_timeout(400)
        await shot(pd, 'clamp-desktop.png')
        await br.close()
    for t in (t1, t2):
        t.cancel()
    for d in (d1, d2):
        shutil.rmtree(d, ignore_errors=True)


asyncio.run(main())
