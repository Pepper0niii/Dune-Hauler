"""Guided calibration tests (calib.py): start at neutral (home), nudge +-1 / +-5 us, marks with a 5 us backoff,
neutral never changed, save to flash, cancel, dead-man, E-STOP / joint OFF / phone leaving, refusals.
Runs the real App with the fake PCA9685."""
import os, sys, shutil, asyncio, json
HERE = os.path.dirname(os.path.abspath(__file__))
SRC = os.path.join(HERE, '..', 'src')
sys.path.insert(0, SRC)
sys.path.insert(0, HERE)
import app as appmod
import calib
from sim import SimHw

DATA = os.path.join(HERE, 'testdata_cal')
fails = []
calib.MOVE_US_S = 800           # 10x faster trips to neutral, so the test is quick (same code path)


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

    def push(self, m):
        self.got.append(json.loads(m))


def make_app():
    return appmod.App(SimHw(), DATA, os.path.join(SRC, 'www'), port=8131, captive=False)


def flash_ch(i):
    with open(os.path.join(DATA, 'channels.json')) as f:
        return json.load(f)[i]


LIM = ('fmn', 'mn', 'c', 'mx', 'fmx')


def lims(c):
    return [c[k] for k in LIM]


async def until(pred, t=6.0):
    end = asyncio.get_event_loop().time() + t
    while not pred():
        if asyncio.get_event_loop().time() > end:
            return False
        await asyncio.sleep(0.02)
    return True


async def main():
    shutil.rmtree(DATA, ignore_errors=True)
    a = make_app()
    a.hw_init()
    for fn in (a.hub.run, a.engine_loop):
        asyncio.create_task(a.keep(fn))
    cl = Cl()
    a.srv.clients.append(cl)
    hb = {'on': True}

    async def heartbeat():
        while True:
            if hb['on']:
                a.m_cal_hold(cl, {})
            await asyncio.sleep(0.3)
    asyncio.create_task(heartbeat())

    def nudge(d, n=1):
        for _ in range(n):
            a.m_cal_nudge(cl, {'d': d})

    def at_rest():
        return a.cal and not a.cal['mv']
    # neutral (home) 1450 is NOT the middle of the factory window 1300..1700
    ok, e = a.change_limits(1, {'fmn': 1300, 'mn': 1350, 'c': 1450, 'mx': 1650, 'fmx': 1700}, factory=True)
    check('setup: factory 1300..1700, limits 1350..1650, neutral 1450', ok, e)
    before = lims(a.ch[1])
    a.eng.set_value(1, 1600, False)

    # refusals
    a.m_cal_start(cl, {'i': 1})
    check('refused while the joint is OFF', a.cal is None and any(m.get('t') == 'toast' and m['k'] == 'err' for m in cl.got))
    a.m_cal_start(cl, {'i': 99})
    check('refused for a bad channel', a.cal is None)
    a.eng.set_en([1], True)
    a.eng.set_master(False)
    a.m_cal_start(cl, {'i': 1})
    check('refused while OUTPUT is off', a.cal is None)
    a.eng.set_master(True)

    # start: goes to NEUTRAL (home 1450), working window widened in memory only
    a.m_cal_start(cl, {'i': 1})
    check('started, MAX side first', a.cal is not None and a.cal['side'] == 'max' and a.cal['home'] == 1450)
    check('working window = factory limits (memory)', a.ch[1]['mn'] == 1300 and a.ch[1]['mx'] == 1700)
    check('goes to neutral, not the middle', await until(lambda: at_rest() and abs(a.eng.cur[1] - 1450) < 0.5), a.eng.cur[1])
    a.store.mark('channels')
    a.store.flush()
    check('flash still has the old limits while calibrating', lims(flash_ch(1)) == before, flash_ch(1))

    # nudges: exactly 1 and 5 us; bad values rejected
    nudge(1)
    check('+1 us', a.ch[1]['v'] == 1451, a.ch[1]['v'])
    nudge(5)
    check('+5 us', a.ch[1]['v'] == 1456, a.ch[1]['v'])
    for bad in (0, 6, -6, 2.5, '3', None, True, 'abc', [1]):
        a.m_cal_nudge(cl, {'d': bad})
    a.m_cal_nudge(cl, {})
    check('bad nudge values rejected (0, 6, -6, 2.5, "3", None, True, text, list, missing)', a.ch[1]['v'] == 1456, a.ch[1]['v'])
    # a max at or below neutral is refused
    nudge(-5)
    nudge(-1, 3)                     # 1447: below neutral
    a.m_cal_mark(cl, {})
    check('MAX below neutral refused', a.cal['hi'] is None and a.cal['side'] == 'max')
    # nudges never pass the factory max
    nudge(5, 60)
    check('nudges stop at factory max 1700', a.ch[1]['v'] == 1700, a.ch[1]['v'])
    nudge(-5, 4)
    nudge(-1, 2)                     # 1678
    await asyncio.sleep(0.2)
    a.m_cal_mark(cl, {})
    check('MAX = mark - 5 = 1673, now MIN side', a.cal['hi'] == 1673 and a.cal['side'] == 'min', a.cal)
    check('returns to neutral after marking', await until(lambda: at_rest() and abs(a.eng.cur[1] - 1450) < 0.5))
    nudge(-1)                        # 1449
    a.m_cal_mark(cl, {})
    check('MIN at/above neutral refused (1449+5 >= 1450)', a.cal['lo'] is None and a.cal['side'] == 'min')
    nudge(-5, 60)
    check('nudges stop at factory min 1300', a.ch[1]['v'] == 1300, a.ch[1]['v'])
    nudge(5, 2)                      # 1310
    a.m_cal_mark(cl, {})
    check('MIN = mark + 5 = 1315, ready to save', a.cal['lo'] == 1315 and a.cal['side'] == 'save', a.cal)
    await until(at_rest)
    a.m_cal_save(cl, {})
    want = [1300, 1315, 1450, 1673, 1700]
    check('saved min/max, neutral unchanged, factory unchanged', a.cal is None and lims(a.ch[1]) == want, lims(a.ch[1]))
    check('saved on flash', lims(flash_ch(1)) == want, flash_ch(1))
    check('back to neutral after saving', await until(lambda: abs(a.eng.cur[1] - 1450) < 0.5))
    a2 = make_app()
    check('survives a reboot', lims(a2.ch[1]) == want, lims(a2.ch[1]))
    del a2
    saved = lims(a.ch[1])

    # cancel restores exactly
    a.m_cal_start(cl, {'i': 1})
    await until(at_rest)
    nudge(5, 60)
    a.m_cal_mark(cl, {})
    a.m_cal_cancel(cl, {})
    await asyncio.sleep(0.1)
    check('cancel restores previous limits exactly', a.cal is None and lims(a.ch[1]) == saved, lims(a.ch[1]))
    check('cancel: flash unchanged', lims(flash_ch(1)) == saved)
    check('cancel: position back inside the limits', saved[1] <= a.ch[1]['v'] <= saved[3], a.ch[1]['v'])

    # STOP during the trip to neutral holds; dead-man stops it without a heartbeat
    a.eng.set_value(1, 1650, False)
    await until(lambda: abs(a.eng.cur[1] - 1650) < 0.5)
    calib.MOVE_US_S = 80
    a.m_cal_start(cl, {'i': 1})
    await asyncio.sleep(0.3)
    a.m_cal_stop(cl, {})
    p = a.eng.cur[1]
    await asyncio.sleep(0.3)
    check('STOP holds mid-way', not a.cal['mv'] and abs(a.eng.cur[1] - p) < 1 and p > 1460, (p, a.eng.cur[1]))
    hb['on'] = False
    a.m_cal_home(cl, {})
    check('dead-man stops the trip to neutral', await until(lambda: not a.cal['mv'], 2.5))
    p = a.eng.cur[1]
    await asyncio.sleep(0.3)
    check('dead-man: joint holds', abs(a.eng.cur[1] - p) < 1 and p > 1460, (p, a.eng.cur[1]))
    hb['on'] = True
    calib.MOVE_US_S = 800
    a.m_cal_cancel(cl, {})

    # E-STOP, joint OFF, phone leaving: calibration ends, limits restored
    a.m_cal_start(cl, {'i': 1})
    await until(at_rest)
    nudge(5, 3)
    a.do_estop('test')
    check('E-STOP aborts calibration', await until(lambda: a.cal is None, 1.0))
    check('E-STOP: previous limits restored, joint off', lims(a.ch[1]) == saved and not a.ch[1]['en'], lims(a.ch[1]))
    a.eng.set_en([1], True)
    a.m_cal_start(cl, {'i': 1})
    await until(at_rest)
    a.eng.set_en([1], False)
    check('joint OFF aborts calibration', await until(lambda: a.cal is None, 1.0) and lims(a.ch[1]) == saved)
    a.eng.set_en([1], True)
    a.m_cal_start(cl, {'i': 1})
    a.m_cal_start(cl, {'i': 2})
    check('only one calibration at a time', a.cal and a.cal['i'] == 1)
    cl.alive = False
    check('phone leaving cancels', await until(lambda: a.cal is None, 1.0) and lims(a.ch[1]) == saved)
    cl.alive = True

    # UNLOCK: the window opens to the whole servo range; marked ends become the new factory limits
    a.m_cal_start(cl, {'i': 1})
    await until(at_rest)
    a.m_cal_unlock(cl, {})
    check('unlock refused without the page confirmation', not a.cal['unl'])
    nudge(5, 60)
    check('locked: still stops at factory max 1700', a.ch[1]['v'] == 1700, a.ch[1]['v'])
    a.m_cal_unlock(cl, {'ok': True})
    check('unlocked: window = servo range 500..2500 (memory)', a.cal['unl'] and a.ch[1]['mn'] == 500 and a.ch[1]['mx'] == 2500)
    a.store.mark('channels')
    a.store.flush()
    check('unlocked: flash still has the old limits', lims(flash_ch(1)) == saved, flash_ch(1))
    nudge(5, 4)
    nudge(1, 2)                      # 1722: past the old factory max
    check('unlocked: nudges go past the old factory max', a.ch[1]['v'] == 1722, a.ch[1]['v'])
    a.m_cal_mark(cl, {})
    check('unlocked MAX: max 1717, new factory max 1722', a.cal['hi'] == 1717 and a.cal['fhi'] == 1722, a.cal)
    await until(at_rest)
    nudge(-5, 40)                    # 1250: below the old factory min
    a.m_cal_mark(cl, {})
    check('unlocked MIN: min 1255, new factory min 1250', a.cal['lo'] == 1255 and a.cal['flo'] == 1250, a.cal)
    await until(at_rest)
    a.m_cal_save(cl, {})
    want = [1250, 1255, 1450, 1717, 1722]
    check('saved with the NEW factory limits, neutral unchanged', a.cal is None and lims(a.ch[1]) == want, lims(a.ch[1]))
    check('new factory limits on flash', lims(flash_ch(1)) == want, flash_ch(1))
    # a later calibration without unlocking stays inside the new factory limits
    a.m_cal_start(cl, {'i': 1})
    await until(at_rest)
    nudge(5, 80)
    check('locked again next time: stops at the new factory max 1722', a.ch[1]['v'] == 1722, a.ch[1]['v'])
    a.m_cal_unlock(cl, {'ok': True})
    nudge(5, 3)
    a.m_cal_cancel(cl, {})
    await asyncio.sleep(0.1)
    check('cancel after unlocking restores everything', a.cal is None and lims(a.ch[1]) == want, lims(a.ch[1]))
    # unlock + mark only one side: the other factory limit stays as it was
    a.m_cal_start(cl, {'i': 1})
    await until(at_rest)
    nudge(5, 40)                     # 1650
    a.m_cal_mark(cl, {})             # locked: max 1645, factory max unchanged
    await until(at_rest)
    a.m_cal_unlock(cl, {'ok': True})
    nudge(-5, 50)                    # 1200
    a.m_cal_mark(cl, {})
    await until(at_rest)
    a.m_cal_save(cl, {})
    check('only the side marked while unlocked changes its factory limit', lims(a.ch[1]) == [1200, 1205, 1450, 1645, 1722], lims(a.ch[1]))
    check('status message is small', len(json.dumps(a.cal_msg())) < 400, len(json.dumps(a.cal_msg())))

    # REVERSE: flips the direction without moving the joint; marks are real pulses; saved with the limits
    def ph():
        return a.eng.phys(1)

    async def settle():                                  # the engine loop follows the target within one tick
        await until(lambda: abs(a.eng.cur[1] - a.ch[1]['v']) < 0.01, 1.0)
    a.m_cal_start(cl, {'i': 1})
    await until(at_rest)
    nudge(5, 10)                                         # 1500 (window 1200..1722, neutral 1450)
    await settle()
    a.m_cal_rev(cl, {})
    await settle()
    check('reverse: joint does not move', a.ch[1]['rv'] and abs(ph() - 1500) < 0.6, ph())
    nudge(5, 2)
    await settle()
    check('reverse: +5 now moves the real pulse DOWN', ph() < 1500, ph())
    a.m_cal_home(cl, {})
    await until(at_rest)
    await settle()
    check('reverse: neutral stays neutral', abs(ph() - 1450) < 0.6, ph())
    nudge(5, 20)                                         # 100 us "up" = 1450 - 100*250/272 = 1358 real
    a.m_cal_mark(cl, {})
    check('reversed MAX lands on the real MIN (1358 + 5)', a.cal['lo'] == 1363 and a.cal['hi'] is None and a.cal['side'] == 'min', a.cal)
    await until(at_rest)
    nudge(-5, 20)                                        # 1450 + 100*272/250 = 1559 real
    a.m_cal_mark(cl, {})
    check('reversed MIN lands on the real MAX (1559 - 5)', a.cal['hi'] == 1554 and a.cal['side'] == 'save', a.cal)
    await until(at_rest)
    a.m_cal_save(cl, {})
    want = [1200, 1363, 1450, 1554, 1722]
    check('reverse saved with the limits', lims(a.ch[1]) == want and a.ch[1]['rv'], (lims(a.ch[1]), a.ch[1]['rv']))
    check('reverse on flash', lims(flash_ch(1)) == want and flash_ch(1)['rv'] is True, flash_ch(1))
    a.eng.set_value(1, a.ch[1]['mx'], False)
    a.eng.cur[1] = a.ch[1]['v']
    check('normal use: MAX end gives the real min pulse', abs(ph() - 1363) < 0.6, ph())
    a.eng.set_value(1, 1450, False)
    a.eng.cur[1] = 1450.0
    a.m_cal_start(cl, {'i': 1})
    await until(at_rest)
    a.m_cal_rev(cl, {})
    a.m_cal_cancel(cl, {})
    await asyncio.sleep(0.1)
    check('cancel puts the direction back', a.cal is None and a.ch[1]['rv'] and lims(a.ch[1]) == want)

    # THE SAVING BUG: a boot profile put the old limits back at every restart. Calibration now updates the loaded profile.
    a.m_prof_save(cl, {'name': 'Arm'})
    a.m_prof_boot(cl, {'name': 'Arm'})
    a.save_now('settings')
    a.m_cal_start(cl, {'i': 1})
    await until(at_rest)
    nudge(5, 10)
    a.m_cal_mark(cl, {})
    await until(at_rest)
    nudge(-5, 10)
    a.m_cal_mark(cl, {})
    await until(at_rest)
    a.m_cal_save(cl, {})
    want = lims(a.ch[1])
    check('calibrated something new', want != [1200, 1363, 1450, 1554, 1722], want)
    check('loaded profile updated too', lims(a.profiles['Arm']['ch'][1]) == want and a.profiles['Arm']['ch'][1]['rv'], a.profiles['Arm']['ch'][1])
    a.store.flush()
    a2 = make_app()                                      # power off / on: the boot profile is applied again
    check('after a restart (boot profile) the calibration is still there', lims(a2.ch[1]) == want and a2.ch[1]['rv'], lims(a2.ch[1]))
    a2.m_prof_load(cl, {'name': 'Arm'})
    check('"Load profile" keeps the calibration too', lims(a2.ch[1]) == want, lims(a2.ch[1]))

    # ===== v3.2: "Set HOME here" in the calibration (team 2026-11-15) - on the REVERSED joint =====
    c1 = a.ch[1]
    old = lims(c1)
    check('v3.2 setup: joint 1 is reversed and on', c1['rv'] and c1['en'], (c1['rv'], c1['en']))
    a.m_cal_start(cl, {'i': 1})
    await until(at_rest)
    nudge(5, 4)
    await asyncio.sleep(0.1)
    real = int(round(a.eng.phys(1, c1['v'])))
    p0 = a.eng.phys(1)
    a.m_cal_sethome(cl, {})
    check('v3.2: Set HOME here = the real pulse where the joint is', a.cal['home'] == real and c1['c'] == real, (a.cal['home'], real))
    check('v3.2: Set HOME does not move the joint (Reverse on)', abs(a.eng.phys(1) - p0) < 0.6, (a.eng.phys(1), p0))
    a.store.mark('channels')
    a.store.flush()
    check('v3.2: flash keeps the old home until Save', flash_ch(1)['c'] == old[2], flash_ch(1)['c'])
    a.m_cal_cancel(cl, {})
    check('v3.2: Cancel puts the old home back', lims(c1) == old, (lims(c1), old))
    # set + save the home alone (min and max kept)
    a.m_cal_start(cl, {'i': 1})
    await until(at_rest)
    nudge(-5, 3)
    await asyncio.sleep(0.1)
    real = int(round(a.eng.phys(1, c1['v'])))
    a.m_cal_sethome(cl, {})
    a.m_cal_save(cl, {})
    want = [old[0], old[1], real, old[3], old[4]]
    check('v3.2: Save with only a new HOME: home changed, min / max kept', lims(c1) == want, (lims(c1), want))
    check('v3.2: ...saved to flash', lims(flash_ch(1)) == want, flash_ch(1))
    check('v3.2: ...and into the loaded profile', lims(a.profiles['Arm']['ch'][1]) == want, a.profiles['Arm']['ch'][1])
    done = [m for m in cl.got if m.get('t') == 'cal' and m.get('phase') == 'done'][-1]
    check('v3.2: page told the new home', done['ok'] and done['saved'].get('c') == real, done)
    a.store.flush()
    a3 = make_app()
    check('v3.2: new home survives a restart (boot profile)', lims(a3.ch[1]) == want, lims(a3.ch[1]))
    # a HOME outside min..max is refused
    a.m_cal_start(cl, {'i': 1})
    await until(at_rest)
    nudge(5, 80)
    a.m_cal_sethome(cl, {})
    check('v3.2: HOME past the max / min refused', a.cal['home'] == want[2], a.cal['home'])
    a.m_cal_cancel(cl, {})
    # save without marks and without a new home is still refused
    a.m_cal_start(cl, {'i': 1})
    await until(at_rest)
    a.m_cal_save(cl, {})
    check('v3.2: Save with nothing new still refused', a.cal is not None)
    a.m_cal_cancel(cl, {})
    # main page: a new Home on a reversed joint no longer moves the joint
    a.eng.set_value(1, c1['mx'], False)
    a.eng.cur[1] = float(c1['v'])
    p0 = a.eng.phys(1)
    ok, e = a.change_limits(1, {'c': want[2] + 10})
    check('v3.2: main page Home edit accepted', ok, e)
    check('v3.2: main page Home edit (Reverse on) keeps the joint still', abs(a.eng.phys(1) - p0) < 0.6, (a.eng.phys(1), p0))

    shutil.rmtree(DATA, ignore_errors=True)
    print('\n%d failure(s)' % len(fails))
    sys.exit(1 if fails else 0)


asyncio.run(main())
