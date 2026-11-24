"""Fake 'ds4' module for the PC simulator and the tests: the same functions as the C module in the v3 firmware
(firmware/usermod/ds4/ds4.c), plus controls a test uses to play the controller.
A real DualShock 4 sends a report every few ms while connected, so read() counts one new report per call unless
the test freezes the link (frozen = connected but silent, like a controller going out of range)."""

S = {'bt': False, 'con': False, 'frozen': False, 'pair': True, 'name': 'Wireless Controller', 'seq': 0,
     'b': 0, 'd': 0, 'm': 0, 'lx': 0, 'ly': 0, 'rx': 0, 'ry': 0, 'l2': 0, 'r2': 0, 'bat': 200}
LOG = []            # every color / rumble / pairing / forget call, for the tests to check

# button bits as Bluepad32 reports them
CROSS, CIRCLE, SQUARE, TRIANGLE, L1, R1 = 0x01, 0x02, 0x04, 0x08, 0x10, 0x20
L3, R3 = 0x100, 0x200                      # stick clicks (Bluepad32 THUMB_L / THUMB_R)
UP, DOWN, RIGHT, LEFT = 1, 2, 4, 8
PS, SHARE, OPTIONS = 1, 2, 4


# ---- the module's real API ----
def start():
    S['bt'] = True


def read():
    if not (S['bt'] and S['con']):
        return None
    if not S['frozen']:
        S['seq'] += 1
    return (S['seq'], S['b'], S['d'], S['m'], S['lx'], S['ly'], S['rx'], S['ry'], S['l2'], S['r2'], S['bat'])


def color(r, g, b):
    LOG.append(('color', (r, g, b)))


def rumble(ms, strength):
    LOG.append(('rumble', ms, strength))


def pairing(on):
    S['pair'] = bool(on)
    LOG.append(('pairing', bool(on)))


def forget():
    LOG.append(('forget',))
    S['con'] = False


def drop():
    S['con'] = False


def info():
    return (S['bt'], S['con'], S['pair'], S['name'] if S['con'] else '', S['seq'])


# ---- test controls ----
def reset():
    S.update(bt=False, con=False, frozen=False, pair=True, seq=0, b=0, d=0, m=0, lx=0, ly=0, rx=0, ry=0, l2=0, r2=0,
             bat=200)
    del LOG[:]


def connect():
    S['con'], S['frozen'] = True, False


def disconnect():
    S['con'] = False


def set(**kw):
    S.update(kw)


def last(kind):
    for e in reversed(LOG):
        if e[0] == kind:
            return e
    return None
