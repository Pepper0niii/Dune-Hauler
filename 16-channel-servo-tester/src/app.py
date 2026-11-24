# 16 Channel Servo Tester - application core: state, WebSocket message handlers (m_*), add-ons, persistence.
# Design: handlers change state and then only ANNOUNCE it on the hub (hub.emit('ch', [3]) ...). Saving, telling the
# phones, profile status, the engine wake-up and the LED are subscribers wired once in wire(); see hub.py.
import json, gc, os
from util import MP, asyncio, sleep_ms, ticks_ms, ticks_diff
from engine import (Engine, NCH, DEFAULT_SETTINGS, SETTINGS_SCHEMA, BUILTIN_PRESETS, new_channel, clean, CH_SCHEMA)
from hub import Hub
from profiles import ProfileMixin
from guard import GuardMixin
from led import LedMixin
from chmsg import ChannelMixin
from calib import CalibMixin
from sec import SecMixin
from pad import PadMixin
from padmap import PadMapMixin
from rec import RecMixin
import limits
from store import Store
from pca9685 import PCA9685
from server import Server, dns_server

NAME = '16 Channel Servo Tester'
VERSION = '3.8.0'
IP = '192.168.4.1'
GC_EVERY = 8 * 1024    # bytes allocated between garbage collections (see main(); v3.1: 8, was 12)
CHIP_KEYS = ('outdrv', 'invrt', 'outne', 'allcall', 'och')
HW_KEYS = ('addr', 'sda', 'scl', 'i2cf', 'oe')
WIFI_KEYS = ('pw', 'wch', 'hide')


def nm(x):
    return str(x).strip()[:24]


class App(ChannelMixin, CalibMixin, SecMixin, PadMixin, PadMapMixin, RecMixin, ProfileMixin, GuardMixin, LedMixin):
    def __init__(self, hw, root, www, port=80, captive=True, safe=False, crash=''):
        self.hw = hw
        self.www = www
        self.captive = captive
        self.safe = safe                  # safe mode: the board crashed repeatedly at start-up (see main.py)
        self.crash = crash                # text of the last crash, shown in the page
        self.name = NAME
        self.t0 = ticks_ms()
        self.logs = []
        self.wifi_n = 0
        self.last_mark = 0
        self.last_client = self.last_act = ticks_ms()
        self.rc = hw.reset_cause() if hasattr(hw, 'reset_cause') else ''
        self.store = Store(root)
        self.s = dict(DEFAULT_SETTINGS)
        self.s.update(clean(self.store.load('settings', {}), SETTINGS_SCHEMA))
        self.ch = self.load_channels(self.store.load('channels', None))
        self.profiles = self.store.load('profiles', {})
        self.scenes = self.store.load('scenes', {})
        self.seqs = self.store.load('seqs', {})
        self.presets = self.store.load('presets', {})
        self.seeded = self.store.load('seeded', [])
        for n in self.store.restored:
            self.log('%s.json was damaged: restored from its backup copy' % n)
        for n, f in (('settings', lambda: self.s), ('channels', lambda: self.ch), ('profiles', lambda: self.profiles),
                     ('scenes', lambda: self.scenes), ('seqs', lambda: self.seqs), ('presets', lambda: self.presets),
                     ('seeded', lambda: self.seeded)):
            self.store.register(n, f)
        self.pad_init()                   # v3: PS4 controller settings (pad.json) and live state
        for n in self.store.restored:     # rewrite a damaged main file from the restored copy straight away
            self.store.mark(n)
        self.store.flush()
        self.addons = {}
        try:
            self.scan_addons()
        except Exception as e:
            self.log('add-on scan failed: %r' % e)
        self.drv = PCA9685(None)
        self.eng = Engine(self.drv, self.s, self.ch)
        self.eng.oe_hook = lambda on: self.hw.oe(self.s['oe'], on)
        self.srv = Server(self, port)
        self.seq = {'name': '', 'step': 0, 'playing': False}
        self.seq_task = None
        self.wake = asyncio.Event()       # wakes the engine loop (it sleeps completely while nothing moves)
        self.led_ev = asyncio.Event()     # wakes the LED loop
        self.hub = Hub(self.log)
        self.wire()
        try:
            self.boot_state()
        except Exception as e:
            self.log('boot state failed: %r - outputs left off' % e)
            self.all_off()
        if safe:
            self.log('SAFE MODE: repeated crashes at start-up, boot profile skipped. Last: ' + crash)
        self.log('boot (%s) v%s' % (self.rc or 'start', VERSION))

    # ---------- the web: everything that reacts to a change is subscribed here, once ----------
    def wire(self):
        on = self.hub.on
        on('val ch ens full', self.s_chan)
        on('set', self.s_set)
        on('master', self.s_master)
        on('ch', self.s_ch)
        on('ens', self.s_ens)
        on('drv', self.s_drv)
        on('lists', self.s_lists)
        on('full', self.s_full)
        on('prof', self.s_prof)
        on('ens set master drv clients full', self.led_refresh)

    def s_chan(self, _=None):             # channel values / config changed: re-drive outputs, remember, count as activity
        self.eng.dirty = True
        self.wake.set()
        self.store.mark('channels')
        self.last_mark = self.last_act = ticks_ms()

    def s_set(self, rb=False):            # settings changed: save at once, tell everyone
        self.eng.dirty = True
        self.wake.set()
        self.save_now('settings')
        self.bc({'t': 's', 's': self.s, 'drv': self.drv_status(), 'rb': bool(rb)})
        if self.s['act']:
            self.hub.emit('prof')

    def s_drv(self, _=None):
        self.bc({'t': 's', 's': self.s, 'drv': self.drv_status(), 'rb': False})

    def s_master(self, _=None):
        self.eng.dirty = True
        self.wake.set()
        self.store.mark('settings')
        self.last_mark = ticks_ms()
        self.bc({'t': 'master', 'on': self.eng.master})

    def s_ch(self, ids=None):
        if ids is not None and len(ids) == 1:
            self.bc({'t': 'ch', 'i': ids[0], 'c': self.ch[ids[0]]})
        else:
            self.send_ch()
        if self.s['act']:
            self.hub.emit('prof')         # which channels now differ from the loaded profile

    def s_ens(self, _=None):
        self.bc({'t': 'ens', 'e': [1 if c['en'] else 0 for c in self.ch]})

    def s_lists(self, _=None):
        self.bc(self.lists())

    def s_full(self, _=None):
        self.send_ch()
        self.bc(self.full(True))
        self.bc({'t': 'ens', 'e': [1 if c['en'] else 0 for c in self.ch]})

    def s_prof(self, _=None):
        self.bc(self.prof_status())

    # ---------- add-ons: each is a folder  www/addons/<id>/  holding addon.json (+ page.html) ----------
    # addon.json: {"title", "desc", "ver", "profile": "<name>", "profile_data": {...}}.  Deleting the folder removes
    # the page AND the profile it shipped with.  Redeploying the folder brings both back.
    def addon_dir(self, aid):
        return self.www + '/addons/' + aid

    @staticmethod
    def safe_id(aid):
        aid = str(aid)
        return aid if aid and all(ch.isalpha() or ch.isdigit() or ch in '-_' for ch in aid) else ''

    def scan_addons(self):
        self.addons = {}
        try:
            names = os.listdir(self.www + '/addons')
        except OSError:
            names = []
        for aid in names:
            if not self.safe_id(aid):
                continue
            try:
                with open(self.addon_dir(aid) + '/addon.json') as f:
                    meta = json.load(f)
            except (OSError, ValueError):
                continue
            if not isinstance(meta, dict):
                continue
            prof = meta.pop('profile_data', None)
            self.addons[aid] = {'id': aid, 'title': str(meta.get('title', aid))[:40], 'desc': str(meta.get('desc', ''))[:140],
                                'ver': str(meta.get('ver', '')), 'profile': str(meta.get('profile', ''))[:24],
                                'page': bool(meta.get('page', True))}
            pn = self.addons[aid]['profile']
            if isinstance(prof, dict) and pn and pn not in self.seeded:
                self.profiles[pn] = prof          # first time this add-on is seen: install its profile once
                self.seeded.append(pn)
                self.store.mark('profiles')
                self.store.mark('seeded')
            del prof, meta
            gc.collect()
        if self.store.dirty:
            self.store.flush()

    def m_addon_del(self, cl, m):
        aid = self.safe_id(m.get('id', ''))
        a = self.addons.get(aid)
        if not a:
            return self.toast(cl, 'Add-on not found', 'err')
        d = self.addon_dir(aid)
        try:
            for fn in os.listdir(d):
                os.remove(d + '/' + fn)
            os.rmdir(d)
        except OSError as e:
            return self.toast(cl, 'Could not delete: %r' % e, 'err')
        pn = a['profile']
        if pn and self.profiles.pop(pn, None) is not None:
            if self.s['bootp'] == pn:
                self.s['bootp'], self.s['boot'] = '', 'off'
                self.store.mark('settings')
            if self.s['act'] == pn:
                self.s['act'] = ''
                self.store.remove('undo')
                self.store.mark('settings')
            self.store.mark('profiles')
        if pn in self.seeded:
            self.seeded.remove(pn)
            self.store.mark('seeded')
        del self.addons[aid]
        self.store.flush()
        self.hub.emit('lists')
        self.hub.emit('set', False)
        self.hub.emit('prof')
        self.log('add-on "%s" deleted' % a['title'])
        self.toast(None, '%s deleted' % a['title'])

    # ---------- load / boot ----------
    def load_channels(self, raw):
        out = []
        for i in range(NCH):
            src = raw[i] if isinstance(raw, list) and i < len(raw) and isinstance(raw[i], dict) else {}
            c = new_channel(src.get('m', 'servo') if src.get('m') in ('servo', 'pwm', 'raw', 'dig') else 'servo')
            c.update(clean(src, CH_SCHEMA))
            for k in limits.ALL:
                if k in src:
                    c[k] = src[k]
            c['en'] = bool(src.get('en', False))
            try:
                c['v'] = float(src.get('v', c['c']))
            except (TypeError, ValueError):
                c['v'] = c['c']
            err = limits.repair(c)             # stored limits must obey the rule, else this channel goes to defaults
            if err:
                self.log('CH%d: saved limits were invalid (%s) - reset to defaults' % (i + 1, err))
            out.append(c)
        return out

    def boot_state(self):
        b = 'off' if self.safe else self.s['boot']
        if b == 'profile' and self.s['bootp'] in self.profiles:
            if not self.s['act']:
                self.keep_undo()          # remember what was there before the boot profile took over
            self.apply_profile(self.s['bootp'])
            self.s['act'] = self.s['bootp']
        elif b != 'restore':
            for c in self.ch:
                c['en'] = False
                c['sw'] = False
        for i, c in enumerate(self.ch):
            self.eng.cur[i] = float(c['v'])

    def hw_init(self):
        s = self.s
        self.hw.oe(s['oe'], self.eng.master)
        try:
            self.drv.i2c = self.hw.i2c(s['sda'], s['scl'], s['i2cf'])
            self.drv.addr = s['addr']
            if self.drv.probe():
                self.drv.configure(self.eng.prescale, s['outdrv'], s['invrt'], s['outne'], s['och'], s['allcall'])
                self.eng.write_all()
        except Exception as e:
            print('hw_init:', repr(e))
            self.drv.present = False

    # ---------- state helpers ----------
    def save_now(self, name):
        self.store.mark(name)
        self.store.flush()

    def drv_status(self):
        e = self.eng
        return {'ok': self.drv.present, 'addr': self.s['addr'], 'ps': e.prescale, 'fa': round(e.freq_act, 3),
                'tu': round(e.tick_us, 5), 'sl': self.drv.sleeping, 'err': self.drv.errors}

    def sysinfo(self):
        return {'t': 'sys', 'up': ticks_diff(ticks_ms(), self.t0) // 1000, 'mem': self.hw.mem(),
                'mm': self.min_mem if self.min_mem < (1 << 29) else 0,
                'mi': self.min_idf if self.min_idf < (1 << 29) else 0, 'cl': self.n_clients(),
                'fs': self.store.free_kb(), 'ip': IP, 'led': self.led_name,
                'wl': self.wifi_n if hasattr(self.hw, 'stations') else -1, 'rc': self.rc, 'safe': self.safe,
                'cr': self.crash}

    def lists(self):
        return {'t': 'lists', 'scenes': {n: sorted(int(k) for k in sc) for n, sc in self.scenes.items()},
                'seqs': self.seqs, 'profs': sorted(self.profiles), 'bootp': self.s['bootp'], 'boot': self.s['boot'],
                'presets': {'b': BUILTIN_PRESETS, 'u': self.presets}, 'addons': list(self.addons.values())}

    def full(self, slim=False):
        d = {'t': 'full', 'name': NAME, 'ver': VERSION, 's': self.s, 'cur': [round(x, 1) for x in self.eng.cur],
             'master': self.eng.master, 'drv': self.drv_status(), 'ip': IP, 'safe': self.safe}
        if not slim:
            d['c'] = self.ch
        return d

    def send_ch(self, cl=None):
        for o in (0, 4, 8, 12):
            m = {'t': 'cpart', 'o': o, 'c': self.ch[o:o + 4]}
            if cl:
                cl.send(m)
            else:
                self.bc(m)

    def bc(self, obj, skip=None):
        self.srv.broadcast(obj, skip=skip)

    def bcl(self, fn):
        # a long list (buttons, recordings): built when each phone's turn comes, so it is not counted against its 8192-byte queue
        for c in self.srv.clients:
            if c.alive:
                c.later(fn)

    def toast(self, cl, msg, kind='ok'):
        m = {'t': 'toast', 'm': msg, 'k': kind}
        if cl:
            cl.send(m)
        else:
            self.bc(m)

    # ---------- server callbacks ----------
    def hello_msgs(self, cl):
        # v2: a page (re)load needs ~9 KB of messages. They are queued as small recipes and each one is only turned
        # into JSON when it is its turn to be sent, so at most one of them is in memory at a time.
        gc.collect()
        later = getattr(cl, 'later', None) or (lambda fn: cl.send(fn()))
        for o in (0, 4, 8, 12):
            later(lambda o=o: {'t': 'cpart', 'o': o, 'c': self.ch[o:o + 4]})
        later(lambda: self.full(True))
        later(self.lists)
        later(self.prof_status)
        later(self.pad_msg)
        return later

    async def hello(self, cl):
        later = self.hello_msgs(cl)
        later(self.seqmsg)
        later(self.sysinfo)
        later(lambda: {'t': 'logs', 'l': self.logs[-15:]})

    async def on_msg(self, cl, m):
        t = str(m.get('t', ''))
        h = getattr(self, 'm_' + t, None)
        if h is None:
            return
        if not self.allow(cl, t):          # sec.py: first-setup lock and per-phone rate limit (E-STOP always passes)
            return
        try:
            h(cl, m)
        except Exception as e:
            print('msg error', m.get('t'), repr(e))
            self.toast(cl, 'Error: %s' % e, 'err')

    @staticmethod
    def ids(m):
        out = []
        for x in m.get('ids', []):
            try:
                x = int(x)
            except (TypeError, ValueError):
                continue
            if 0 <= x < NCH and x not in out:
                out.append(x)
        return out

    # ---------- channel control ----------
    def m_hello(self, cl, m):
        self.hello_msgs(cl)

    def m_ping(self, cl, m):
        pass

    # ---------- driver / settings ----------
    def m_drv(self, cl, m):
        d = clean(m.get('d', {}), SETTINGS_SCHEMA)
        d.pop('act', None)          # which profile is loaded is only changed by the profile messages
        if not d:
            return
        s = self.s
        old = dict(s)
        s.update(d)
        timing = 'freq' in d or 'osc' in d
        if timing:
            self.eng.recalc()
        if any(k in d and d[k] != old[k] for k in HW_KEYS) or any(k in d and d[k] != old[k] for k in CHIP_KEYS):
            self.hw_init()
        elif timing and self.drv.present:
            try:
                self.drv.set_prescale(self.eng.prescale)
                self.eng.write_all()
            except OSError:
                self.drv.present = False
        if 'bootp' in d or 'boot' in d:
            self.hub.emit('lists')
        self.hub.emit('set', any(k in d and d[k] != old[k] for k in WIFI_KEYS))

    def m_sleep(self, cl, m):
        if self.drv.present:
            self.drv.sleep(m.get('on', False))
            if not m.get('on', False):
                self.eng.write_all()
        self.hub.emit('drv')

    def m_swrst(self, cl, m):
        try:
            self.drv.i2c and self.drv.soft_reset()
        except OSError:
            pass
        self.hw_init()
        self.hub.emit('drv')
        self.toast(cl, 'Software reset sent, driver re-initialised')

    def m_reinit(self, cl, m):
        self.hw_init()
        self.hub.emit('drv')
        self.toast(cl, 'PCA9685 found' if self.drv.present else 'PCA9685 not found', 'ok' if self.drv.present else 'err')

    def m_scan(self, cl, m):
        a = self.drv.scan() if self.drv.i2c else []
        cl.send({'t': 'scan', 'a': a})

    def m_sys(self, cl, m):
        cl.send(self.sysinfo())

    def m_reboot(self, cl, m):
        self.hub.flush()
        self.store.flush()
        self.toast(None, 'Rebooting...', 'warn')
        asyncio.create_task(self.reboot_soon())

    async def reboot_soon(self):
        await sleep_ms(600)
        self.hw.reboot()

    def m_factory(self, cl, m):
        self.store.wipe()
        self.toast(None, 'Factory reset - rebooting...', 'warn')
        asyncio.create_task(self.reboot_soon())

    # ---------- backup / restore ----------
    async def export(self, w):
        w.write(('{"app":"%s","ver":"%s"' % (NAME, VERSION)).encode())
        for name, obj in (('settings', self.s), ('channels', self.ch), ('profiles', self.profiles),
                          ('scenes', self.scenes), ('seqs', self.seqs), ('presets', self.presets)):
            # v3.2: one channel / one profile at a time. Dumping all 16 channels at once needed ~10 KB in one piece;
            # with the phones connected that failed and the download stopped after ~2.7 KB (found 2026-11-15).
            w.write(b',"' + name.encode() + b'":')
            if isinstance(obj, list):
                w.write(b'[')
                for n, item in enumerate(obj):
                    w.write((b',' if n else b'') + json.dumps(item).encode())
                    await w.drain()
                w.write(b']')
            elif isinstance(obj, dict) and name != 'settings':
                w.write(b'{')
                for n, key in enumerate(list(obj)):
                    w.write((b',' if n else b'') + json.dumps(key).encode() + b':' + json.dumps(obj[key]).encode())
                    await w.drain()
                w.write(b'}')
            else:
                w.write(json.dumps(obj).encode())
            await w.drain()
            gc.collect()
        w.write(b'}')
        await w.drain()

    def import_part(self, part, body):
        try:
            obj = json.loads(body)
        except ValueError:
            return False, 'not valid JSON'
        try:
            if part == 'settings' and isinstance(obj, dict):
                obj.pop('master', None)
                self.s.update(clean(obj, SETTINGS_SCHEMA))
                self.eng.recalc()
                self.hw_init()
                self.save_now('settings')
            elif part == 'channels' and isinstance(obj, list):
                new = self.load_channels(obj)
                for i in range(NCH):
                    self.ch[i].clear()
                    self.ch[i].update(new[i])
                    self.eng.cur[i] = float(new[i]['v'])
                self.eng.last = [None] * NCH
                self.save_now('channels')
            elif part in ('profiles', 'scenes', 'seqs', 'presets') and isinstance(obj, dict):
                dst = getattr(self, part)
                for k, v in obj.items():
                    if isinstance(v, dict):
                        dst[nm(k)] = v
                self.save_now(part)
            else:
                return False, 'unknown part'
        except Exception as e:
            return False, repr(e)
        self.log('imported ' + part)
        self.hub.emit('full')
        self.hub.emit('lists')
        self.hub.emit('prof')
        return True, 'imported ' + part

    # ---------- background tasks (each sleeps until needed; none of them polls) ----------
    async def engine_loop(self):
        live_t = 0
        while True:
            busy = False
            try:
                busy = self.eng.tick()
                if self.eng.changed:
                    if not self.srv.clients:
                        self.eng.changed = False
                    else:
                        now = ticks_ms()
                        if ticks_diff(now, live_t) >= 66:        # live positions to the phones, at most 15 per second
                            self.eng.changed = False
                            live_t = now
                            self.srv.broadcast(json.dumps({'t': 'live', 'c': [round(x, 1) for x in self.eng.cur]}).encode(),
                                               live=True)
            except Exception as e:
                print('engine:', repr(e))
            if busy or self.eng.changed:
                await sleep_ms(20)
            else:
                self.wake.clear()
                await self.wake.wait()                           # idle: no work at all until the hub wakes us
                self.eng.t_last = ticks_ms() - 20                # first step after a rest is one normal step long

    async def main(self):
        for fn in (self.hub.run, self.led_loop, self.engine_loop, self.house_loop, self.button_task, self.pad_loop):
            asyncio.create_task(self.keep(fn))
        self.hw.wifi(self.s, NAME)
        self.hw_init()
        await self.srv.start()
        if MP:
            # v2: collect garbage after every 12 KB allocated, not only when the heap is full. When it gets full the
            # heap GROWS by taking a big block (measured: ~60 KB) of the Wi-Fi / socket memory and keeps it.
            # (The formula in the MicroPython docs, mem_free/4 + mem_alloc, let ~70 KB of garbage pile up first.)
            gc.collect()
            gc.threshold(GC_EVERY)
        self.booted = True
        self.led_refresh()
        if self.captive:
            asyncio.create_task(self.keep(lambda: dns_server(IP)))
        gc.collect()
        print('%s v%s ready - Wi-Fi "%s" -> http://%s/ (free RAM %d KB)' % (NAME, VERSION, NAME, IP, self.hw.mem() // 1024))
        await asyncio.Event().wait()
