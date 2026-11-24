"""The /pad page at 390 px width (a phone) from the desktop simulator, with a simulated controller and three recordings.
    python dev/shot_pad.py <out.png>          one full-page screenshot
    python dev/shot_pad.py <out.png> --ui     ...and clicks through the page (assign, taken button, E-STOP, reset, coupler,
                                              rename, play, delete) printing PASS / FAIL
Needs Chrome installed and playwright (requirements-dev.txt)."""
import os, sys, shutil, json, asyncio

HERE = os.path.dirname(os.path.abspath(__file__))
SRC = os.path.join(HERE, '..', 'src')
sys.path.insert(0, SRC)
sys.path.insert(0, HERE)
import app as appmod  # noqa: E402
import ds4  # noqa: E402
from sim import SimHw  # noqa: E402
from playwright.async_api import async_playwright  # noqa: E402

PORT = 8111
fails = []


def check(name, cond, extra=''):
    print(('PASS ' if cond else 'FAIL ') + name + (' ' + str(extra) if not cond else ''))
    if not cond:
        fails.append(name)


def seed(data):
    # three small recordings on flash, as the controller would have made them: [t (10 ms), lift change, grip change] rows
    os.makedirs(data, exist_ok=True)
    for n, name, rows in ((1, 'Rec 1', [[0, 15000, 15000], [100, 3000, 0], [100, 0, 2500], [150, -2500, 0], [50, 0, -2500]]),
                          (2, 'Wave', [[0, 15200, 15000], [60, 1500, 0], [60, -3000, 0], [60, 3000, 0], [60, -1500, 0]]),
                          (3, 'Grab and drop', [[0, 15000, 14000], [80, 0, 3000], [200, 2000, 0], [80, 0, -3000], [150, -2000, 0]])):
        with open(os.path.join(data, 'rec%d.json' % n), 'w') as f:
            json.dump({'n': name, 'j': [1, 2], 'd': [x for r in rows for x in r]}, f)


async def main(out, ui):
    data = os.path.join(HERE, 'shotdata_pad')
    shutil.rmtree(data, ignore_errors=True)
    seed(data)
    a = appmod.App(SimHw(), data, os.path.join(SRC, 'www'), port=PORT, captive=False)
    task = asyncio.create_task(a.main())
    await asyncio.sleep(0.6)
    ds4.connect()
    ds4.set(bat=190)
    await asyncio.sleep(0.6)
    async with async_playwright() as p:
        br = await p.chromium.launch(channel='chrome')
        ctx = await br.new_context(viewport={'width': 390, 'height': 844}, device_scale_factor=2, is_mobile=True, has_touch=True)
        pg = await ctx.new_page()
        dialogs = []

        async def on_dialog(d):
            dialogs.append(d.message)
            await d.accept('Renamed take' if d.type == 'prompt' else None)
        pg.on('dialog', lambda d: asyncio.ensure_future(on_dialog(d)))
        await pg.goto('http://127.0.0.1:%d/pad' % PORT)
        await pg.wait_for_timeout(4500)          # let the "controller connected" pop-up fade
        await pg.screenshot(path=out, full_page=True)
        print('wrote', out)
        over = await pg.evaluate('document.documentElement.scrollWidth > document.documentElement.clientWidth')
        check('no sideways scrolling at 390 px', not over)
        if ui:
            sel = lambda b: 'select[data-b="%s"]' % b
            check('page shows 15 buttons with their functions', await pg.locator('#bmap select').count() == 15
                  and await pg.eval_on_selector(sel('circle'), 'e=>e.value') == 'cr'
                  and await pg.eval_on_selector(sel('ps'), 'e=>e.value') == 'estop')
            check('recordings listed (3, with sizes)', await pg.locator('#recs .rec').count() == 3)
            await pg.select_option(sel('square'), 'home')
            await pg.wait_for_timeout(400)
            check('assign Square = HOME on the page: saved on the board, effective at once', a.pad['bm']['square'] == 'home')
            check('...the old function was freed and the page says so', 'freed' in await pg.inner_text('#toast') and 'Left coupler' in await pg.inner_text('#toast'),
                  await pg.inner_text('#toast'))
            await pg.select_option(sel('ps'), '')
            await pg.wait_for_timeout(400)
            check('E-STOP cannot be unassigned from the page', a.pad['bm']['ps'] == 'estop'
                  and await pg.eval_on_selector(sel('ps'), 'e=>e.value') == 'estop', await pg.inner_text('#toast'))
            await pg.select_option(sel('triangle'), 'p2')
            await pg.wait_for_timeout(400)
            check('a recording goes on a button', a.pad['bm']['triangle'] == 'p2')
            await pg.select_option('select[data-cp="0"]', '9')
            await pg.wait_for_timeout(400)
            check('coupler channel edited on the page (Right coupler = CH10)', a.pad['cp'][0] == 9, a.pad['cp'])
            await pg.click('#recs [data-ren="2"]')
            await pg.wait_for_timeout(500)
            check('rename from the page', a.recs[2][0] == 'Renamed take' and 'Renamed take' in await pg.inner_text('#recs'), a.recs)
            await pg.click('#recs [data-del="3"]')
            await pg.wait_for_timeout(500)
            check('delete from the page (asks first)', 3 not in a.recs and dialogs and 'Delete' in dialogs[-1] and await pg.locator('#recs .rec').count() == 2)
            a.eng.set_master(True)
            a.eng.set_en([1, 2], True)
            await pg.click('#recs [data-play="1"]')
            await pg.wait_for_timeout(700)
            check('Play from the page: REC / PLAY badge with the name', a.rr['m'] in ('ease', 'play') and 'PLAY' in await pg.inner_text('#recb') and 'Rec 1' in await pg.inner_text('#recb'),
                  (a.rr['m'], await pg.inner_text('#recb')))
            await pg.screenshot(path=out.replace('.png', '-playing.png'))
            await pg.click('#recs [data-play="1"]')
            await pg.wait_for_timeout(500)
            check('...and the button stops it', a.rr['m'] == '' and not await pg.is_visible('#recb'))
            pg.on('dialog', lambda d: None)
            await pg.click('#bmreset')
            await pg.wait_for_timeout(500)
            from padmap import DEFAULT_BM
            check('reset to the defaults from the page', a.pad['bm'] == DEFAULT_BM, a.pad['bm'])
            check('...the page shows them', await pg.eval_on_selector(sel('square'), 'e=>e.value') == 'cl')
        await br.close()
    task.cancel()
    shutil.rmtree(data, ignore_errors=True)


asyncio.run(main(os.path.abspath(sys.argv[1]), '--ui' in sys.argv))
print('%d failure(s)' % len(fails))
sys.exit(1 if fails else 0)
