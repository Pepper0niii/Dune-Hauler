# The hub: the one place where "something changed" is announced and everything that cares listens.
# A handler only says WHAT changed:  hub.emit('ch', [3])  -  it never calls save / broadcast / LED / engine itself.
# Subscribers (saving, phones, profile status, LED, engine wake-up) register once with hub.on(topic, fn).
# Announcements made in one burst are merged, so a burst of edits sends ONE message per topic, and one failing
# subscriber can never stop the others.
from util import asyncio, sleep_ms

# Order matters: data first, derived views (profile status, LED) last.
ORDER = ('val', 'ch', 'ens', 'master', 'set', 'lists', 'full', 'clients', 'drv', 'prof')


class Hub:
    def __init__(self, log=print):
        self.subs = {}
        self.pend = {}
        self.ev = asyncio.Event()
        self.log = log

    def on(self, topics, fn):
        for t in topics.split():
            self.subs.setdefault(t, []).append(fn)

    def emit(self, topic, arg=None):
        if topic in self.pend:
            old = self.pend[topic]
            if old is None or arg is None:
                arg = None                                         # None = "everything"
            elif isinstance(old, list):
                arg = old + [x for x in arg if x not in old]       # channel ids: union
            else:
                arg = bool(old or arg)                             # flags such as "reboot needed": OR
        self.pend[topic] = arg
        self.ev.set()

    def flush(self):
        """Deliver everything announced so far (also callable directly, e.g. before a reboot)."""
        for _ in range(3):                      # subscribers may announce more topics (e.g. 'ch' -> 'prof')
            if not self.pend:
                return
            for t in ORDER:
                if t in self.pend:
                    arg = self.pend.pop(t)
                    for fn in self.subs.get(t, ()):
                        try:
                            fn(arg)
                        except Exception as e:
                            self.log('hub %s: %r' % (t, e))

    async def run(self):
        while True:
            await self.ev.wait()
            self.ev.clear()
            await sleep_ms(0)                   # let the rest of the current burst of messages land first
            self.flush()
