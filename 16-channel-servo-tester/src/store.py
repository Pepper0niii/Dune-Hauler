# Persistent JSON storage in the ESP flash. Writes are atomic (temp file + rename),
# and are debounced: mark() a name dirty, flush() writes the dirty ones.
import os, json


class Store:
    def __init__(self, root):
        self.root = root
        self.src = {}      # name -> callable returning the object to save
        self.dirty = set()
        try:
            os.mkdir(root)
        except OSError:
            pass

    def path(self, name):
        return self.root + '/' + name + '.json'

    def load(self, name, default):
        try:
            with open(self.path(name)) as f:
                return json.load(f)
        except Exception:
            return default

    def save(self, name, obj):
        p = self.path(name)
        t = p + '.tmp'
        with open(t, 'w') as f:
            json.dump(obj, f)
        try:
            os.rename(t, p)
        except OSError:
            try:
                os.remove(p)
            except OSError:
                pass
            os.rename(t, p)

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
        try:
            for f in os.listdir(self.root):
                os.remove(self.root + '/' + f)
        except OSError:
            pass

    def free_kb(self):
        try:
            s = os.statvfs(self.root)
            return (s[0] * s[3]) // 1024
        except Exception:
            return -1
