"""Shared helpers for the 3.8 pad tests (test_assign.py, test_coupler.py, test_rec.py): the real App + fake PCA9685 +
the fake 'ds4' controller, stepped by hand with a simulated clock (like test_pad.py)."""
import os, sys, shutil, json
HERE = os.path.dirname(os.path.abspath(__file__))
SRC = os.path.join(HERE, '..', 'src')
sys.path.insert(0, SRC)
sys.path.insert(0, HERE)
import ds4                                  # the fake (dev/ds4.py)
import app as appmod
from sim import SimHw

T = [100000]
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

    def send(self, m):
        self.got.append(m)

    def push(self, m):
        self.got.append(json.loads(m))

    def later(self, fn):                # the real Client builds the message when its turn comes; here at once
        self.got.append(json.loads(json.dumps(fn())))

    def toasts(self):
        return [m['m'] for m in self.got if m.get('t') == 'toast']


def make_app(data, port=8134):
    a = appmod.App(SimHw(), data, os.path.join(SRC, 'www'), port=port, captive=False)
    a.hw_init()
    return a


def run(a, secs, dt=0.02):
    for _ in range(max(1, int(round(secs / dt)))):
        T[0] += int(dt * 1000)
        a.pad_step(ds4.read(), T[0], dt)


def press(a, secs=0.06, **kw):
    """Push a button (b= / d= / m= bits of the fake controller) for a moment and let go."""
    old = {k: ds4.S[k] for k in kw}
    ds4.set(**kw)
    run(a, secs)
    ds4.set(**old)
    run(a, 0.06)


def start(data, cl=None):
    """Fresh data, the calibrated Project Clamp v19 limits, controller connected and the joints ON (SHARE 1 s)."""
    shutil.rmtree(data, ignore_errors=True)
    ds4.reset()
    a = make_app(data)
    if cl:
        a.srv.clients.append(cl)
    a.change_limits(1, {'fmn': 1300, 'mn': 1305, 'c': 1500, 'mx': 1915, 'fmx': 1920}, True)
    a.change_limits(2, {'fmn': 997, 'mn': 1002, 'c': 1500, 'mx': 1872, 'fmx': 1877}, True)
    a.eng.set_value(1, 1500)
    a.eng.set_value(2, 1500)
    a.pad_set({'arm': False})
    a.s['rveven'] = False
    ds4.start()
    ds4.connect()
    run(a, 0.1)
    arm(a)
    return a


def arm(a):
    ds4.set(m=ds4.SHARE)
    run(a, 1.1)
    ds4.set(m=0)
    run(a, 0.1)
