# Persistent JSON storage in the ESP flash. Writes are atomic (temp file + rename),
# and are debounced: mark() a name dirty, flush() writes the dirty ones.
import os, json
from util import ticks_ms, ticks_diff


def same(a, b):
    """Deep compare of what was read back with what was written (tuples read back as lists; floats may differ in the
    last digit on MicroPython's single-precision floats)."""
    if isinstance(a, dict):
        return isinstance(b, dict) and len(a) == len(b) and all(k in b and same(a[k], b[k]) for k in a)
    if isinstance(a, (list, tuple)):
        return isinstance(b, (list, tuple)) and len(a) == len(b) and all(same(x, y) for x, y in zip(a, b))
    if isinstance(a, float) or isinstance(b, float):
        try:
            return abs(a - b) <= 1e-4 * max(1.0, abs(a))
        except TypeError:
            return False
    return a == b


class Store:
    _fk = None          # cached free flash (KB) and when it was measured
    _fkt = 0

    def __init__(self, root):
        self.root = root
        self.restored = []  # names that had to be loaded from the .bak copy
        self._ex = {}      # name -> does <name>.json exist (cache for exists())
        self.src = {}      # name -> callable returning the object to save
        self.dirty = set()
        try:
            os.mkdir(root)
        except OSError:
            pass

    def path(self, name):
        return self.root + '/' + name + '.json'

    def load(self, name, default):
        # main file first; if it is missing or damaged (power loss mid-write) fall back to the previous copy (.bak)
        p = self.path(name)
        for q in (p, p + '.bak'):
            try:
                with open(q) as f:
                    obj = json.load(f)
                if q != p:
                    self.restored.append(name)
                return obj
            except Exception:
                pass
        return default

    def exists(self, name):
        # os.stat hits the flash file system (slow on the ESP32), so the answer is remembered; save / remove / wipe
        # keep it current.
        r = self._ex.get(name)
        if r is None:
            try:
                os.stat(self.path(name))
                r = True
            except OSError:
                r = False
            self._ex[name] = r
        return r

    def remove(self, name):
        self._ex[name] = False
        p = self.path(name)
        for q in (p, p + '.bak'):
            try:
                os.remove(q)
            except OSError:
                pass

    @staticmethod
    def _mv(a, b):
        try:
            os.rename(a, b)
        except OSError:
            try:
                os.remove(b)
            except OSError:
                pass
            os.rename(a, b)

    def save(self, name, obj):
        # new data goes to .tmp first, the current file is kept as .bak, then .tmp takes its place: at every moment
        # either the new or the previous version is complete on flash, so a power cut can never leave nothing.
        # v2: the .tmp copy is read back and compared before it replaces anything, so a bad flash write or a power cut
        # during the write can never replace good data. If the check fails, an error is raised and nothing changed.
        p = self.path(name)
        t = p + '.tmp'
        with open(t, 'w') as f:
            json.dump(obj, f)
        with open(t) as f:
            back = json.load(f)
        if not same(back, obj):
            raise OSError('read-back check failed for ' + name)
        del back
        self._ex[name] = True
        try:
            os.stat(p)
            self._mv(p, p + '.bak')
        except OSError:
            pass
        self._mv(t, p)

    def register(self, name, getter):
        self.src[name] = getter

    def mark(self, name):
        self.dirty.add(name)

    def flush(self):
        for name in list(self.dirty):
            self.dirty.discard(name)
            try:
                self.save(name, self.src[name]())
            except Exception as e:
                print('store: save failed', name, e)

    def wipe(self):
        self._ex = {}
        try:
            for f in os.listdir(self.root):
                os.remove(self.root + '/' + f)
        except OSError:
            pass

    def free_kb(self):
        # os.statvfs on LittleFS walks the whole file system (~100 ms on the ESP32), so the answer is cached for 30 s
        now = ticks_ms()
        if self._fk is not None and ticks_diff(now, self._fkt) < 30000:
            return self._fk
        try:
            s = os.statvfs(self.root)
            self._fk = (s[0] * s[3]) // 1024
        except Exception:
            self._fk = -1
        self._fkt = now
        return self._fk
