# 16 Channel Servo Tester v2 - the ONE place where a channel's limits change.
# Limits: 'mn' min, 'c' home, 'mx' max, and the factory limits 'fmn' / 'fmx' they must stay inside.
# Rule:  fmn <= mn <= c <= mx <= fmx   (and mn < mx).   All five are whole numbers.
# A change names the fields it changes; only those change. The whole new set is checked first: if anything is
# wrong, NOTHING changes and the reason comes back. Nothing is ever adjusted silently to make a value fit.
from util import clamp

MODE_RANGE = {'servo': (500, 2500), 'pwm': (0, 100), 'raw': (0, 4096), 'dig': (0, 1)}
MODE_HOME = {'servo': 1500, 'pwm': 0, 'raw': 0, 'dig': 0}
LABEL = {'mn': 'Min', 'c': 'Home', 'mx': 'Max', 'fmn': 'Factory min', 'fmx': 'Factory max'}
KEYS = ('mn', 'c', 'mx')
ALL = ('fmn', 'mn', 'c', 'mx', 'fmx')


def to_int(v):
    """A whole number, or None. Accepts an int, a float without a fraction, or text made of digits (optional '-').
    Rejects True/False, None, '', ' ', '12.5', '1e3', 'abc', NaN and infinity."""
    if isinstance(v, bool):
        return None
    if isinstance(v, int):
        return v
    if isinstance(v, float):
        if v != v or v - v != 0 or v != int(v):
            return None
        return int(v)
    if isinstance(v, str):
        s = v.strip()
        n = s[1:] if s[:1] == '-' else s
        if n and len(n) < 7 and n.isdigit():
            return int(s)
    return None


def defaults(mode):
    lo, hi = MODE_RANGE[mode]
    return {'fmn': lo, 'mn': lo, 'c': MODE_HOME[mode], 'mx': hi, 'fmx': hi}


def current(c):
    """The channel's limit set as it is now (factory limits default to the mode's full range)."""
    lo, hi = MODE_RANGE.get(c.get('m'), (0, 1))
    return {'fmn': c.get('fmn', lo), 'mn': c['mn'], 'c': c['c'], 'mx': c['mx'], 'fmx': c.get('fmx', hi)}


def check(mode, d):
    """'' if the full set d obeys the rule, else a message a person can read."""
    rng = MODE_RANGE.get(mode)
    if rng is None:
        return 'Unknown mode'
    for k in ALL:
        if to_int(d.get(k)) is None:
            return '%s must be a whole number' % LABEL[k]
    lo, hi = rng
    for k in ('fmn', 'fmx'):
        if not lo <= d[k] <= hi:
            return '%s %d is outside what %s mode allows (%d..%d)' % (LABEL[k], d[k], mode, lo, hi)
    for a, b in (('fmn', 'mn'), ('mn', 'c'), ('c', 'mx'), ('mx', 'fmx')):
        if d[a] > d[b]:
            if a == 'fmn':
                return '%s %d is below the factory limit %d' % (LABEL[b], d[b], d[a])
            if b == 'fmx':
                return '%s %d is above the factory limit %d' % (LABEL[a], d[a], d[b])
            return '%s %d must not be above %s %d' % (LABEL[a], d[a], LABEL[b], d[b])
    if d['mn'] >= d['mx']:
        return 'Min %d must be below Max %d' % (d['mn'], d['mx'])
    return ''


def set_limits(c, d, factory=False):
    """THE function that changes limits. c: channel dict, changed in place only if the whole new set is valid.
    d: {field name: value}; names from KEYS (plus 'fmn' / 'fmx' when factory=True). Returns (ok, message)."""
    if not isinstance(d, dict) or not d:
        return False, 'Nothing to change'
    names = ALL if factory else KEYS
    new = current(c)
    for k, v in d.items():
        if k not in names:
            return False, 'Field "%s" cannot be changed here' % k
        n = to_int(v)
        if n is None:
            return False, '%s must be a whole number (got "%s")' % (LABEL[k], str(v)[:12])
        if n < 0:
            return False, '%s must not be negative' % LABEL[k]
        new[k] = n
    err = check(c.get('m'), new)
    if err:
        return False, err
    for k in ALL:
        c[k] = new[k]
    c['v'] = clamp(c['v'], new['mn'], new['mx'])
    return True, ''


def reset(c, mode):
    """Mode change / channel reset: the limits become that mode's defaults (a whole new valid set)."""
    c['m'] = mode
    c.update(defaults(mode))
    c['v'] = c['c']


def repair(c):
    """For channels read from flash, a profile or an import (older versions stored decimals such as 1270.4):
    round min / factory min up and max / factory max down, so the range only ever gets narrower, then check the rule.
    Returns '' if the channel is fine, else the reason it was reset to its mode's defaults."""
    m = c.get('m') if c.get('m') in MODE_RANGE else 'servo'
    lo, hi = MODE_RANGE[m]
    try:
        d = {'fmn': c.get('fmn', lo), 'mn': c['mn'], 'c': c['c'], 'mx': c['mx'], 'fmx': c.get('fmx', hi)}
        for k in ('fmn', 'mn'):
            x = float(d[k])
            d[k] = int(x) if x == int(x) or x < 0 else int(x) + 1
        for k in ('mx', 'fmx'):
            d[k] = int(float(d[k]))
        d['c'] = int(float(d['c']) + 0.5)
        err = check(m, d)
    except Exception as e:
        err = 'unreadable limits (%r)' % e
    if err:
        reset(c, m)
        return err
    c['m'] = m
    for k in ALL:
        c[k] = d[k]
    c['v'] = clamp(c.get('v', d['c']), d['mn'], d['mx'])
    return ''
