"""v3 PS4 controller tests (pad.py) with the fake 'ds4' module (dev/ds4.py) and the real App + fake PCA9685.
Every condition the team asked for: connect / reconnect, buttons held while connecting, joints off, Share hold,
speed and position mode, dead zone, limits (+ buzz), L2 / R2, D-pad repeat, HOME, L1 / R1 levels, E-STOP (also during
calibration), calibration lock-out, disconnect, signal frozen + back, failsafe, Reverse, phone + controller together,
settings validation + saved across a restart, controller switched off in the app, pairing / forget, mapping changes,
digital channel, battery, loop hiccup, no Bluetooth firmware."""
import os, sys, shutil, json, asyncio
HERE = os.path.dirname(os.path.abspath(__file__))
SRC = os.path.join(HERE, '..', 'src')
sys.path.insert(0, SRC)
sys.path.insert(0, HERE)
import ds4                                  # the fake (dev/ds4.py)
import app as appmod
import pad as padmod
from sim import SimHw

DATA = os.path.join(HERE, 'testdata_pad')
fails = []
T = [100000]


def check(name, cond, extra=''):
    print(('PASS ' if cond else 'FAIL ') + name + (' ' + str(extra) if not cond else ''))
    if not cond:
        fails.append(name)


class Cl:
    alive = True
    live = None

    def __init__(self):
        self.got = []

    def send(self, m):
        self.got.append(m)

    def push(self, m):
        self.got.append(json.loads(m))


def make_app():
    a = appmod.App(SimHw(), DATA, os.path.join(SRC, 'www'), port=8133, captive=False)
    a.hw_init()
    return a


def run(a, secs, dt=0.02):
    for _ in range(max(1, int(round(secs / dt)))):
        T[0] += int(dt * 1000)
        a.pad_step(ds4.read(), T[0], dt)


def toasts(cl):
    return [m['m'] for m in cl.got if m.get('t') == 'toast']


async def main():
    shutil.rmtree(DATA, ignore_errors=True)
    ds4.reset()
    a = make_app()
    cl = Cl()
    a.srv.clients.append(cl)
    # Project Clamp v19 as calibrated on the real arm (downloaded from the board 2026-11-15): both joints REVERSED
    ok1, e1 = a.change_limits(1, {'fmn': 1300, 'mn': 1305, 'c': 1500, 'mx': 1915, 'fmx': 1920}, True)
    ok2, e2 = a.change_limits(2, {'fmn': 997, 'mn': 1002, 'c': 1500, 'mx': 1872, 'fmx': 1877}, True)
    a.eng.cfg(1, {'rv': True})
    a.eng.cfg(2, {'rv': True})
    check('setup: calibrated v19 limits accepted', ok1 and ok2, (e1, e2))
    lift, grip = a.ch[1], a.ch[2]
    a.eng.set_value(1, 1500)
    a.eng.set_value(2, 1500)

    a.pad_set({'arm': False})                            # the original 3.0 checks: joints stay OFF on connect
    a.s['rveven'] = False                                # ...and speeds in value-us (v3.3 checks are further down)
    # --- no controller yet ---
    ds4.start()
    run(a, 0.2)
    check('no controller: nothing happens', not a.pst['con'] and lift['v'] == 1500)

    # --- connect, with a button already held: nothing moves, joints stay OFF ---
    ds4.set(m=ds4.PS, ly=-512)
    ds4.connect()
    run(a, 0.04)
    check('connect: shown as connected, toast + buzz', a.pst['con'] and 'PS4 controller connected' in toasts(cl)
          and ds4.last('rumble'))
    check('PS held while connecting is NOT an E-STOP', not any('EMERGENCY' in t for t in toasts(cl)))
    run(a, 0.5)
    check('joints OFF: stick does nothing', lift['v'] == 1500 and not lift['en'])
    check('light bar dim white while the joints are off', ds4.last('color')[1] == padmod.COLORS['off'], ds4.last('color'))
    ds4.set(m=0, ly=0)
    run(a, 0.1)

    # --- Share held: < 1 s nothing, >= 1 s joints ON (and OUTPUT on) ---
    a.eng.set_master(False)
    ds4.set(m=ds4.SHARE)
    run(a, 0.6)
    check('Share held 0.6 s: nothing yet', not lift['en'])
    run(a, 0.5)
    check('Share held 1 s: OUTPUT on + mapped joints ON', a.eng.master and lift['en'] and grip['en'])
    run(a, 1.5)
    check('keeping Share held does not toggle again', lift['en'])
    ds4.set(m=0)
    run(a, 0.1)
    check('light bar green (normal speed, armed)', ds4.last('color')[1] == padmod.COLORS[2] == (0, 200, 0))

    # --- speed mode (default), level 1 = full range in 2 s ---
    rng = lift['mx'] - lift['mn']
    ds4.set(ly=-512)                                    # stick fully UP
    run(a, 0.5)
    want = 1500 + rng / 2.0 * 0.5
    check('speed: full stick 0.5 s = a quarter of the range', abs(lift['v'] - want) < 3, (lift['v'], want))
    ds4.set(ly=0)
    v = lift['v']
    run(a, 1.0)
    check('speed: let go = stays where it is', lift['v'] == v)
    check('Reverse respected: logical UP = lower real pulse', a.eng.phys(1, lift['v']) < 1500, a.eng.phys(1, lift['v']))
    ds4.set(ly=-30)                                      # 6 %: inside the 10 % dead zone
    run(a, 1.0)
    check('dead zone: a small touch does nothing', lift['v'] == v)
    ds4.LOG[:] = []
    ds4.set(ly=-512)
    run(a, 3.0)
    check('speed: stops exactly at max', lift['v'] == lift['mx'], lift['v'])
    rum = [e for e in ds4.LOG if e[0] == 'rumble']
    check('v3.2: keeps rumbling while the stick pushes into the limit', len(rum) >= 5 and all(e[1] == padmod.LIM_PULSE_MS for e in rum), rum)
    ds4.set(ly=0)
    run(a, 0.1)
    ds4.LOG[:] = []
    run(a, 1.0)
    check('v3.2: let go = rumble stops (no new pulses)', not ds4.last('rumble'), ds4.LOG)
    ds4.set(ly=-512)
    run(a, 0.5)
    check('v3.2: pushing again while already at max rumbles again', len([e for e in ds4.LOG if e[0] == 'rumble']) >= 2
          and lift['v'] == lift['mx'], ds4.LOG)
    ds4.set(ly=511)
    run(a, 5.0)
    check('speed: stops exactly at min', lift['v'] == lift['mn'], lift['v'])
    ds4.set(ly=0)

    # --- L2 / R2 on the grip ---
    a.eng.set_value(2, 1500)
    ds4.set(r2=1023)
    run(a, 0.3)
    check('R2 = grip + (close)', grip['v'] > 1500)
    g = grip['v']
    ds4.set(r2=1023, l2=1023)
    run(a, 0.3)
    check('L2 + R2 together = no move', grip['v'] == g)
    ds4.set(r2=0, l2=1023)
    run(a, 0.6)
    check('L2 = grip - (open)', grip['v'] < g)
    ds4.set(l2=0)

    # --- L1 / R1 speed levels ---
    check('v3.5: 5 levels, default normal (2 = 2 s per full travel)', a.pad['sp'] == [80, 40, 20, 10, 5] and a.pad['lvl'] == 2)
    for _ in range(5):
        ds4.set(b=ds4.L1)
        run(a, 0.04)
        ds4.set(b=0)
        run(a, 0.04)
    check('L1 lowers the level, stops at very slow (0)', a.pad['lvl'] == 0)
    for lv, secs in ((0, 8.0), (1, 4.0), (3, 1.0), (4, 0.5)):
        a.pad_set({'lvl': lv})
        a.eng.set_value(1, 1500)
        ds4.set(ly=-512)
        run(a, 0.2)
        ds4.set(ly=0)
        run(a, 0.02)
        want = min(lift['mx'], 1500 + rng / secs * 0.2)
        check('v3.5: level %d: full range in %g s' % (lv, secs), abs(lift['v'] - want) < 3, (lift['v'], want))
    for _ in range(6):
        ds4.set(b=ds4.R1)
        run(a, 0.04)
        ds4.set(b=0)
        run(a, 0.04)
    check('R1 raises the level, stops at very fast (4)', a.pad['lvl'] == 4)

    # --- D-pad steps ---
    a.eng.set_value(2, 1500)
    ds4.set(d=ds4.RIGHT)
    run(a, 0.02)
    check('D-pad right: exactly one step (5 us)', grip['v'] == 1505, grip['v'])
    run(a, 0.3)
    check('no repeat before 0.4 s', grip['v'] == 1505, grip['v'])
    run(a, 0.5)
    check('held: repeats every 0.15 s after that', 1515 <= grip['v'] <= 1525, grip['v'])
    ds4.set(d=0)
    run(a, 0.1)
    # v3.4 (team): D-pad up / down = faster / slower, like R1 / L1; the lift no longer steps with them
    a.pad_set({'lvl': 2})
    a.eng.set_value(1, 1500)
    ds4.LOG[:] = []
    ds4.set(d=ds4.UP)
    run(a, 0.04)
    check('v3.4: D-pad up = faster (normal -> fast) + short buzz', a.pad['lvl'] == 3 and ds4.last('rumble')[1] == 50, (a.pad['lvl'], ds4.LOG))
    run(a, 1.0)
    check('v3.4: holding D-pad up does not repeat, lift does not move', a.pad['lvl'] == 3 and lift['v'] == 1500, (a.pad['lvl'], lift['v']))
    for _ in range(2):
        ds4.set(d=0)
        run(a, 0.04)
        ds4.set(d=ds4.UP)
        run(a, 0.04)
    check('v3.6: light follows the speed: very fast = RED', ds4.last('color')[1] == (255, 0, 0), ds4.last('color'))
    check('v3.4: already fastest (very fast, 4): stays, longer buzz', a.pad['lvl'] == 4 and ds4.last('rumble')[1] == 250, (a.pad['lvl'], ds4.last('rumble')))
    for _ in range(5):
        ds4.set(d=0)
        run(a, 0.04)
        ds4.set(d=ds4.DOWN)
        run(a, 0.04)
    check('v3.6: light follows the speed: very slow = blue', ds4.last('color')[1] == (0, 0, 255), ds4.last('color'))
    check('v3.4: D-pad down = slower, stops at very slow', a.pad['lvl'] == 0 and ds4.last('rumble')[1] == 250, (a.pad['lvl'], ds4.last('rumble')))
    check('v3.4: lift did not move with D-pad up / down', lift['v'] == 1500, lift['v'])
    ds4.set(d=0)
    run(a, 0.04)
    a.pad_set({'lvl': 3})
    ds4.set(d=ds4.DOWN | ds4.RIGHT)
    run(a, 0.04)
    check('v3.4: D-pad down + right together: slower AND grip step', a.pad['lvl'] == 2 and grip['v'] > 1520, (a.pad['lvl'], grip['v']))
    ds4.set(d=0)
    run(a, 0.1)
    a.pad_set({'lvl': 3})
    a.eng.set_value(2, 1500)
    ds4.set(d=ds4.RIGHT)
    run(a, 0.02)
    ds4.set(d=0)
    run(a, 0.04)
    ds4.set(d=ds4.LEFT)
    run(a, 0.02)
    ds4.set(d=0)
    run(a, 0.04)
    ds4.set(d=ds4.LEFT)
    run(a, 0.02)
    ds4.set(d=0)
    check('D-pad right/left = grip +5 / -5', grip['v'] == 1495, grip['v'])

    # --- Cross = HOME ---
    a.eng.set_value(1, 1700)
    ds4.set(b=ds4.CROSS)
    run(a, 0.04)
    ds4.set(b=0)
    check('v3.2: Cross = HOME glides (not instant)', 1500 < lift['v'] < 1700, lift['v'])
    run(a, 1.5)
    check('Cross = HOME (neutral 1500)', lift['v'] == 1500 and grip['v'] == 1500, (lift['v'], grip['v']))

    # --- position mode ---
    ds4.set(m=ds4.OPTIONS)
    run(a, 0.04)
    ds4.set(m=0)
    run(a, 0.04)
    check('Options: position mode (light keeps the speed colour)', a.pad['mode'] == 'pos' and ds4.last('color')[1] == padmod.COLORS[a.pad['lvl']])
    ds4.set(ly=-256)                                     # ~half up (after the dead zone: (0.5-0.1)/0.9)
    run(a, 1.0)
    half = 1500 + (0.5 - 0.1) / 0.9 * (lift['mx'] - 1500)
    check('position: half stick = half way to max', abs(lift['v'] - half) < 3, (lift['v'], half))
    ds4.set(ly=-512)
    run(a, 1.0)
    check('position: full stick = max', lift['v'] == lift['mx'], lift['v'])
    ds4.set(ly=0)
    run(a, 1.5)
    check('position: let go = back to neutral', lift['v'] == 1500, lift['v'])
    a.m_set(cl, {'t': 'set', 'i': 1, 'v': 1600})
    run(a, 1.0)
    check('position: after returning, a phone command is NOT pulled back', lift['v'] == 1600, lift['v'])
    ds4.set(m=ds4.OPTIONS)
    run(a, 0.04)
    ds4.set(m=0)
    run(a, 0.04)
    check('Options again: speed mode', a.pad['mode'] == 'spd')
    run(a, 1.0)
    check('speed mode, stick centred: phone value kept', lift['v'] == 1600)

    # --- loop hiccup: a 2 s pause counts as at most 0.1 s of movement ---
    a.eng.set_value(1, 1500)
    ds4.set(ly=-512)
    T[0] += 2000
    a.pad_step(ds4.read(), T[0], 0.1)
    ds4.set(ly=0)
    check('hiccup: no big jump', lift['v'] - 1500 <= rng / 1.0 * 0.1 + 1, lift['v'])

    # --- calibration: controller locked out except E-STOP ---
    a.eng.set_value(1, 1500)
    a.m_cal_start(cl, {'i': 1})
    check('calibration started', a.cal is not None)
    ds4.set(ly=-512, d=ds4.UP, b=ds4.CROSS)
    run(a, 0.5)
    check('during calibration the sticks / D-pad / Cross do nothing', abs(lift['v'] - 1500) < 1 and a.cal is not None,
          lift['v'])
    check('light bar purple while calibrating', ds4.last('color')[1] == padmod.COLORS['cal'])
    ds4.set(ly=0, d=0, b=0, m=ds4.PS)
    run(a, 0.04)
    ds4.set(m=0)
    await asyncio.sleep(0.2)                             # the calibration task notices the joints went off
    check('PS during calibration = E-STOP, calibration ends', a.cal is None and not lift['en'] and not grip['en'])
    check('light bar white after E-STOP', ds4.last('color')[1] == padmod.COLORS['stop'] == (255, 255, 255))
    ds4.set(ly=-512)
    run(a, 0.5)
    check('after E-STOP the sticks do nothing', not lift['en'] and lift['v'] == a.ch[1]['v'])
    ds4.set(ly=0, m=ds4.SHARE)
    run(a, 1.1)
    ds4.set(m=0)
    run(a, 0.04)
    check('Share 1 s after E-STOP: joints back ON, speed colour again', lift['en'] and ds4.last('color')[1] == padmod.COLORS[a.pad['lvl']])

    # --- failsafe: no phone, controller connected = no failsafe stop ---
    a.s['fs'] = 2
    a.srv.clients.remove(cl)
    from util import ticks_ms
    for n in range(4):
        T[0] = ticks_ms()                                # the housekeeping uses the real clock
        run(a, 1.0)
        a.guard_tick(100 + n)
    check('failsafe does not fire while the controller is live', lift['en'])

    # --- signal frozen (out of range): E-STOP after 1 s; signal back: stays OFF ---
    a.srv.clients.append(cl)
    ds4.set(frozen=True)
    run(a, 0.8)
    check('frozen 0.8 s: still on', lift['en'])
    run(a, 0.4)
    check('frozen > 1 s: E-STOP (all outputs off)', not lift['en'] and not grip['en'])
    check('phones told: controller lost', any('controller lost' in t for t in toasts(cl)))
    ds4.set(frozen=False, ly=-512)
    run(a, 0.5)
    check('signal back: still OFF, stick ignored until Share', not lift['en'])
    ds4.set(ly=0)
    run(a, 0.1)
    a.s['fs'] = 0

    # --- disconnect while ON: E-STOP ---
    ds4.set(m=ds4.SHARE)
    run(a, 1.1)
    ds4.set(m=0)
    run(a, 0.04)
    check('joints ON again', lift['en'])
    ds4.disconnect()
    run(a, 0.3)
    check('disconnect: E-STOP, shown as not connected', not lift['en'] and not a.pst['con'])
    ds4.connect()
    run(a, 0.1)
    check('reconnect: connected, joints still OFF', a.pst['con'] and not lift['en'])

    # --- settings from the phone: validated, saved, survive a restart ---
    a.m_pad_cfg(cl, {'t': 'pad_cfg', 'd': {'dz': 99, 'st': 'x', 'mode': 'fly', 'ls': 40, 'lvl': 7}})
    check('bad settings rejected', a.pad['dz'] == 10 and a.pad['st'] == 5 and a.pad['mode'] == 'spd' and a.pad['ls'] == 1)
    a.m_pad_cfg(cl, {'t': 'pad_cfg', 'd': {'dz': 15, 'st': 10, 'lsi': True}})
    check('good settings applied', a.pad['dz'] == 15 and a.pad['st'] == 10 and a.pad['lsi'])
    a.store.flush()
    with open(os.path.join(DATA, 'pad.json')) as f:
        saved = json.load(f)
    check('settings saved to flash (pad.json)', saved.get('st') == 10 and saved.get('lsi') is True, saved)
    b = make_app()
    check('settings survive a restart', b.pad['st'] == 10 and b.pad['dz'] == 15 and b.pad['lsi'])

    # --- invert + mapping changes ---
    ds4.set(m=ds4.SHARE)
    run(a, 1.1)
    ds4.set(m=0)
    run(a, 0.04)
    a.eng.set_value(1, 1500)
    ds4.set(ly=-512)
    run(a, 0.3)
    check('invert on: stick UP moves the joint DOWN', lift['v'] < 1500, lift['v'])
    ds4.set(ly=0)
    a.m_pad_cfg(cl, {'t': 'pad_cfg', 'd': {'lsi': False, 'ls': -1, 'rs': 1}})
    a.eng.set_value(1, 1500)
    ds4.set(ly=-512)
    run(a, 0.3)
    check('left stick unmapped: no move', lift['v'] == 1500)
    ds4.set(ly=0, ry=-512)
    run(a, 0.3)
    check('right stick mapped to CH2: moves it', lift['v'] > 1500)
    ds4.set(ry=0)
    a.m_cfg(cl, {'t': 'cfg', 'i': 5, 'd': {'m': 'dig'}})
    a.m_pad_cfg(cl, {'t': 'pad_cfg', 'd': {'rs': 5}})
    a.eng.set_en([5], True)
    ds4.set(ry=-512)
    run(a, 0.3)
    check('digital channel is never driven by a stick', a.ch[5]['v'] == 0, a.ch[5]['v'])
    ds4.set(ry=0)
    a.m_pad_cfg(cl, {'t': 'pad_cfg', 'd': {'ls': 1, 'rs': -1}})

    # --- battery, pairing, forget, controller switched off in the app ---
    cl.got[:] = []
    ds4.set(bat=60)
    run(a, 0.04)
    check('battery change sent to the phones', any(m.get('t') == 'pad' and m.get('bat') == 60 for m in cl.got))
    # v3.1 pairing WINDOW (the search for new controllers takes the radio from Wi-Fi): never on by itself
    check('pairing window closed by default', a.pk['pend'] is None and a.pad_msg()['pair'] == 0)
    a.m_pad_pair(cl, {'t': 'pad_pair', 'on': True})
    check('Pair button: search on, window 60 s', ds4.last('pairing') == ('pairing', True) and
          58 <= a.pad_msg()['pair'] <= 60, a.pad_msg()['pair'])
    run(a, 30)
    check('still open after 30 s, ~30 s left', ds4.S['pair'] and 28 <= a.pad_msg()['pair'] <= 31, a.pad_msg()['pair'])
    run(a, 31)
    check('closes by itself after 60 s', not ds4.S['pair'] and a.pk['pend'] is None and a.pad_msg()['pair'] == 0)
    a.m_pad_pair(cl, {'t': 'pad_pair', 'on': True})
    a.m_pad_pair(cl, {'t': 'pad_pair', 'on': False})
    check('tap again: closed at once', not ds4.S['pair'] and a.pk['pend'] is None)
    a.m_pad_pair(cl, {'t': 'pad_pair', 'on': 'yes'})
    check('only on: true opens it', a.pk['pend'] is None)
    a.m_pad_cfg(cl, {'t': 'pad_cfg', 'd': {'pwin': 5}})
    check('window shorter than 15 s rejected', a.pad['pwin'] == 60)
    a.m_pad_cfg(cl, {'t': 'pad_cfg', 'd': {'pwin': 120}})
    check('window length 120 s accepted', a.pad['pwin'] == 120)
    a.m_pad_cfg(cl, {'t': 'pad_cfg', 'd': {'pwin': 60, 'pair': True}})
    check('old "pair" setting ignored (no permanent search any more)', a.pk['pend'] is None and 'pair' not in a.pad)
    a.m_pad_cfg(cl, {'t': 'pad_cfg', 'd': {'on': False}})
    run(a, 0.1)
    check('controller switched off in the app: ignored (as disconnected)', not a.pst['con'])
    a.m_pad_pair(cl, {'t': 'pad_pair', 'on': True})
    a.m_pad_cfg(cl, {'t': 'pad_cfg', 'd': {'on': True}})
    run(a, 0.1)
    check('switched on again: connected', a.pst['con'])
    check('a controller connecting closes the pairing window', a.pk['pend'] is None and not ds4.S['pair'])
    a.m_pad_forget(cl, {'t': 'pad_forget'})
    run(a, 0.1)
    check('forget: passed to Bluetooth, controller gone', ds4.last('forget') and not a.pst['con'])

    # ===== v3.2 (team, 2026-11-15) with his NEW calibration from the board =====
    shutil.rmtree(DATA, ignore_errors=True)
    ds4.reset()
    e = make_app()
    ecl = Cl()
    e.srv.clients.append(ecl)
    okl, el = e.change_limits(1, {'fmn': 1245, 'mn': 1250, 'c': 1500, 'mx': 1951, 'fmx': 1956}, True)
    okg, eg = e.change_limits(2, {'fmn': 735, 'mn': 1600, 'c': 1800, 'mx': 2245, 'fmx': 2256}, True)
    e.eng.cfg(1, {'rv': True})
    e.eng.cfg(2, {'rv': True})
    check('v3.2 setup: team calibration accepted', okl and okg, (el, eg))
    L, G = e.ch[1], e.ch[2]
    e.eng.set_value(1, 1500)
    e.eng.set_value(2, 1800)
    e.eng.set_en([1, 2], False)                          # boot profile: joints come up OFF (profiles store no "on")
    e.s['rveven'] = False                                # 3.2 checks measure value-us (v3.3 checks below)
    check('v3.2: auto-arm is on by default', e.pad['arm'] is True and e.pad['hs'] == 3)
    ds4.start()
    ds4.connect()
    run(e, 0.1)
    check('v3.2: first connect after power-up = joints ON, ready to drive', L['en'] and G['en'] and e.eng.master)
    check('v3.2: ...and they did not jump (still at their positions)', L['v'] == 1500 and G['v'] == 1800, (L['v'], G['v']))
    ds4.set(ly=-512)
    run(e, 0.3)
    check('v3.2: stick drives right away (no phone, no SHARE)', L['v'] > 1500, L['v'])
    ds4.set(ly=0)
    run(e, 0.1)
    ds4.set(m=ds4.PS)
    run(e, 0.04)
    ds4.set(m=0)
    ds4.disconnect()
    run(e, 0.3)
    ds4.connect()
    run(e, 0.1)
    check('v3.2: after an E-STOP + reconnect: NOT armed again by itself (SHARE 1 s)', not L['en'] and not G['en'])
    ds4.set(m=ds4.SHARE)
    run(e, 1.1)
    ds4.set(m=0)
    run(e, 0.04)
    check('v3.2: SHARE 1 s still arms', L['en'] and G['en'])
    # position mode: holding the stick at the end keeps rumbling
    e.pad_set({'mode': 'pos'})
    ds4.LOG[:] = []
    ds4.set(ly=-512)
    run(e, 2.0)
    rum = [x for x in ds4.LOG if x[0] == 'rumble']
    check('v3.2: position mode, stick held at the end = keeps rumbling', L['v'] == L['mx'] and len(rum) >= 5, (L['v'], len(rum)))
    ds4.set(ly=0)
    run(e, 2.0)
    ds4.LOG[:] = []
    run(e, 0.5)
    check('v3.2: position mode, let go = rumble stops', not ds4.last('rumble'))
    e.pad_set({'mode': 'spd'})
    # D-pad held at the end rumbles too
    e.eng.set_value(2, G['mx'])
    ds4.LOG[:] = []
    ds4.set(d=ds4.RIGHT)
    run(e, 1.0)
    ds4.set(d=0)
    check('v3.2: D-pad held into the limit keeps rumbling', len([x for x in ds4.LOG if x[0] == 'rumble']) >= 3)
    # HOME speed
    e.m_pad_cfg(ecl, {'t': 'pad_cfg', 'd': {'hs': 0}})
    e.m_pad_cfg(ecl, {'t': 'pad_cfg', 'd': {'hs': 21}})
    e.m_pad_cfg(ecl, {'t': 'pad_cfg', 'd': {'hs': '2.5'}})
    e.m_pad_cfg(ecl, {'t': 'pad_cfg', 'd': {'hs': True}})
    check('v3.2: HOME speed 0 / 21 / 2.5 / True rejected', e.pad['hs'] == 3, e.pad['hs'])
    e.eng.set_value(1, L['mx'])
    ds4.set(b=ds4.CROSS)
    run(e, 0.04)
    ds4.set(b=0)
    run(e, 0.5)
    rng = L['mx'] - L['mn']
    moved = L['mx'] - L['v']
    check('v3.2: HOME at 3 s per full travel (0.54 s -> ~18 % of the range)', abs(moved - rng * 0.54 / 3) < rng * 0.03, (moved, rng))
    run(e, 2.0)
    check('v3.2: HOME arrives exactly at neutral', L['v'] == L['c'] and G['v'] == G['c'], (L['v'], G['v']))
    e.m_pad_cfg(ecl, {'t': 'pad_cfg', 'd': {'hs': 1}})
    check('v3.2: HOME speed 1 s accepted', e.pad['hs'] == 1)
    e.eng.set_value(1, L['mx'])
    ds4.set(b=ds4.CROSS)
    run(e, 0.04)
    ds4.set(b=0)
    run(e, 0.5)
    check('v3.2: faster HOME (1 s per full travel): not there after 0.54 s', L['v'] != L['c'], L['v'])
    run(e, 0.2)
    check('v3.2: faster HOME (1 s per full travel): there after 0.74 s (needs 451/701 = 0.64 s)', L['v'] == L['c'], L['v'])
    e.m_pad_cfg(ecl, {'t': 'pad_cfg', 'd': {'hs': 5}})
    e.eng.set_value(1, L['mx'])
    ds4.set(b=ds4.CROSS)
    run(e, 0.04)
    ds4.set(b=0, ly=-512)
    run(e, 0.3)
    check('v3.2: moving the stick during HOME takes the joint back', L['v'] == L['mx'] and 1 not in e.pk['home'], L['v'])
    ds4.set(ly=0)
    run(e, 3.0)
    check('v3.2: ...the other joint still finished its HOME', G['v'] == G['c'], G['v'])
    e.eng.set_value(1, L['mx'])
    ds4.set(b=ds4.CROSS)
    run(e, 0.04)
    ds4.set(b=0, m=ds4.PS)
    run(e, 0.04)
    ds4.set(m=0)
    v = L['v']
    run(e, 1.0)
    check('v3.2: E-STOP cancels a HOME glide', L['v'] == v and not e.pk['home'])
    e.m_pad_cfg(ecl, {'t': 'pad_cfg', 'd': {'arm': False}})
    e.m_pad_cfg(ecl, {'t': 'pad_cfg', 'd': {'arm': 'yes'}})
    check('v3.2: auto-arm can be switched off (and junk rejected)', e.pad['arm'] is False)
    f = make_app()
    check('v3.2: HOME speed + auto-arm saved across a restart', f.pad['hs'] == 5 and f.pad['arm'] is False, f.pad)
    ds4.reset()

    # ===== v3.3: no slow-down near the end close to home (Reverse), team's NEW profile 2026-11-16 =====
    shutil.rmtree(DATA, ignore_errors=True)
    ds4.reset()
    g = make_app()
    okl, el = g.change_limits(1, {'fmn': 1245, 'mn': 1250, 'c': 1777, 'mx': 1951, 'fmx': 1956}, True)
    okg, eg = g.change_limits(2, {'fmn': 735, 'mn': 1241, 'c': 1773, 'mx': 1835, 'fmx': 2256}, True)
    g.eng.cfg(1, {'rv': True})
    g.eng.cfg(2, {'rv': True})
    check('v3.3 setup: new profile limits accepted', okl and okg, (el, eg))
    L = g.ch[1]
    check('v3.3: "same speed all the way" is on by default', g.s['rveven'] is True)
    ds4.start()
    ds4.connect()
    run(g, 0.1)
    g.pad_set({'lvl': 2})                                # normal: full range in 2 s = 350.5 real us/s

    def real_speed(start, secs, ly):
        g.eng.set_value(1, start)
        p0 = g.eng.phys(1, L['v'])
        ds4.set(ly=ly)
        run(g, secs)
        ds4.set(ly=0)
        run(g, 0.04)
        return abs(g.eng.phys(1, L['v']) - p0) / secs
    want = (1951 - 1250) / 2.0
    fast_side = real_speed(1777, 0.4, -512)             # value up = real pulse DOWN (long side 1250..1777)
    slow_side = real_speed(1777, 0.4, 511)              # value down = real pulse UP (short side 1777..1951)
    check('v3.3: long side of home: normal real speed', abs(fast_side - want) < want * 0.08, (fast_side, want))
    check('v3.3: short side (near max 1951): SAME real speed, no slow-down', abs(slow_side - want) < want * 0.08, (slow_side, want))
    g.m_drv(Cl(), {'t': 'drv', 'd': {'rveven': False}})
    check('v3.3: setting can be switched off', g.s['rveven'] is False)
    slow_old = real_speed(1777, 0.4, 511)
    check('v3.3: switched off = the old behaviour (3x slower near max)', slow_old < want * 0.45, (slow_old, want))
    g.m_drv(Cl(), {'t': 'drv', 'd': {'rveven': True}})
    # D-pad: 5 us steps are 5 REAL us on both sides
    g.eng.set_value(2, 1773)
    ds4.set(d=ds4.LEFT)
    run(g, 0.02)
    ds4.set(d=0)
    run(g, 0.04)
    check('v3.3: D-pad step on the short side = 5 real us', abs(g.eng.phys(2, g.ch[2]['v']) - 1778) < 0.6, g.eng.phys(2, g.ch[2]['v']))
    # limits still exact, rumble still works
    g.eng.set_value(1, 1777)
    ds4.LOG[:] = []
    ds4.set(ly=511)
    run(g, 1.5)
    ds4.set(ly=0)
    check('v3.3: still stops exactly at the end (real 1951)', g.eng.phys(1, L['v']) == 1951 and L['v'] == L['mn'], (L['v'], g.eng.phys(1, L['v'])))
    check('v3.3: still rumbles at the end', len([x for x in ds4.LOG if x[0] == 'rumble']) >= 3)
    # HOME glide at real speed: from the near end (174 real us) at 3 s per 701 us = ~0.75 s, not 2.2 s
    ds4.set(b=ds4.CROSS)
    run(g, 0.04)
    ds4.set(b=0)
    run(g, 0.9)
    check('v3.3: HOME from the near end at real speed (~0.75 s)', L['v'] == L['c'], L['v'])
    # a timed scene move: both joints arrive together
    g.eng.set_value(1, 1777)
    g.eng.set_value(2, 1773)
    g.eng.cur[1], g.eng.cur[2] = 1777.0, 1773.0
    g.eng.apply_scene({'1': [1, 1250], '2': [1, 1835]}, 1.0)
    v1, v2 = g.eng.vel[1], g.eng.vel[2]
    check('v3.3: timed scene: speeds in REAL us (174 and 532 us in 1 s)', abs(v1 - 174) < 1 and abs(v2 - 532) < 1, (v1, v2))
    cur = 1777.0
    for _ in range(40):                                  # what the engine loop does: 1 s in 25 ms steps
        cur = g.eng.move_by(1, cur, -v1 * 0.025)
    check('v3.3: timed scene: joint arrives at the end in the set time', abs(g.eng.phys(1, cur) - 1951) < 1.5, g.eng.phys(1, cur))
    ds4.reset()

    # ===== v3.5: old 3-level setting moves to the same speed on the 5-level scale, exactly once =====
    shutil.rmtree(DATA, ignore_errors=True)
    os.makedirs(DATA, exist_ok=True)
    with open(os.path.join(DATA, 'pad.json'), 'w') as f:
        json.dump({'lvl': 0, 'mode': 'spd'}, f)          # 3.4 board: "slow" (4 s)
    h = make_app()
    check('v3.5: old "slow" (4 s) becomes level 1 = slow 4 s', h.pad['lvl'] == 1 and h.pad['sp'][1] == 40, h.pad)
    h.store.flush()
    h2 = make_app()
    check('v3.5: ...and a second boot does not move it again', h2.pad['lvl'] == 1, h2.pad)
    h2.pad_set({'lvl': 4})
    # the five times are editable (controller page), strictly checked
    for bad in ([80, 40, 20, 10], [80, 40, 20, 10, 0], [80, 40, 20, 10, 601], [80, 40, 20, 10, 'x'], [80, 40, 20, 10, 2.5], 50, 'fast'):
        h2.m_pad_cfg(Cl(), {'t': 'pad_cfg', 'd': {'sp': bad}})
    check('v3.5: bad time lists rejected (4 values, 0, 601, text, 2.5, number, text)', h2.pad['sp'] == [80, 40, 20, 10, 5], h2.pad['sp'])
    h2.m_pad_cfg(Cl(), {'t': 'pad_cfg', 'd': {'sp': [120, 60, 30, 15, 3]}})
    check('v3.5: new times accepted', h2.pad['sp'] == [120, 60, 30, 15, 3], h2.pad['sp'])
    h2.store.flush()
    h3 = make_app()
    check('v3.5: very fast + the new times saved across a restart', h3.pad['lvl'] == 4 and h3.pad['sp'] == [120, 60, 30, 15, 3], h3.pad)
    check('v3.5: the times take little room (pad.json < 300 bytes)', os.path.getsize(os.path.join(DATA, 'pad.json')) < 300,
          os.path.getsize(os.path.join(DATA, 'pad.json')))
    # the edited time is really used: very fast = 0.3 s per full travel now
    h3.change_limits(1, {'fmn': 1245, 'mn': 1250, 'c': 1777, 'mx': 1951, 'fmx': 1956}, True)
    h3.s['rveven'] = False
    h3.eng.set_en([1], True)
    ds4.reset()
    ds4.start()
    ds4.connect()
    run(h3, 0.1)
    h3.eng.set_en([1], True)
    h3.eng.set_value(1, 1250)
    ds4.set(ly=-512)
    run(h3, 0.1)
    ds4.set(ly=0)
    run(h3, 0.02)
    want = 1250 + 701 / 0.3 * 0.1
    check('v3.5: an edited time drives the stick speed (very fast 0.3 s)', abs(h3.ch[1]['v'] - want) < 4, (h3.ch[1]['v'], want))
    ds4.reset()

    # ===== v3.7: something wrong (servo driver not found) = blinking red =====
    ds4.reset()
    ds4.start()
    ds4.connect()
    run(h3, 0.1)
    h3.drv.present = False
    ds4.LOG[:] = []
    run(h3, 1.2)
    cols = [x[1] for x in ds4.LOG if x[0] == 'color']
    check('v3.7: driver missing: light blinks red / off', cols.count((255, 0, 0)) >= 2 and cols.count((0, 0, 0)) >= 2, cols)
    check('v3.7: ...about 3 changes a second, not a flood', 3 <= len(cols) <= 6, len(cols))
    h3.drv.present = True
    run(h3, 0.1)
    check('v3.7: driver back: normal speed colour again', ds4.last('color')[1] == padmod.COLORS[h3.pad['lvl']], ds4.last('color'))
    h3.safe = True
    ds4.LOG[:] = []
    run(h3, 1.2)
    check('v3.7: safe mode also blinks red', (255, 0, 0) in [x[1] for x in ds4.LOG if x[0] == 'color'])
    h3.safe = False
    ds4.reset()

    # --- with Bluetooth running the board takes 2 phones, not 3 (RAM) ---
    d = make_app()
    t = asyncio.create_task(d.pad_loop())
    await asyncio.sleep(0.05)
    check('Bluetooth running: phone limit 2', d.srv.max_cl == 2, d.srv.max_cl)
    t.cancel()

    # --- status message for the page is small ---
    check('status message is small', len(json.dumps(a.pad_msg())) < 400, len(json.dumps(a.pad_msg())))

    # --- firmware without Bluetooth (v2 image / PC without the fake) ---
    saved_mod = padmod.ds4
    padmod.ds4 = None
    c = make_app()
    await c.pad_loop()                                   # returns at once
    check('no Bluetooth firmware: the feature just stays off', c.pst is not None)
    padmod.ds4 = saved_mod

    shutil.rmtree(DATA, ignore_errors=True)
    print('\n%d failure(s)' % len(fails))
    sys.exit(1 if fails else 0)


asyncio.run(main())
