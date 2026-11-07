# 16 Channel Servo Tester - application logic (state, persistence, message handlers).
import json, gc, os
from util import MP, asyncio, sleep_ms, ticks_ms, ticks_diff
from engine import (Engine, NCH, DEFAULT_SETTINGS, SETTINGS_SCHEMA, BUILTIN_PRESETS, new_channel, clean, CH_SCHEMA)
from store import Store
from pca9685 import PCA9685
from server import Server, dns_server

NAME = '16 Channel Servo Tester'
VERSION = '1.0.0'
IP = '192.168.4.1'
CHIP_KEYS = ('outdrv', 'invrt', 'outne', 'allcall', 'och')
HW_KEYS = ('addr', 'sda', 'scl', 'i2cf', 'oe')
WIFI_KEYS = ('pw', 'open', 'wch', 'hide')


def nm(x):
    return str(x).strip()[:24]


class App:
    def __init__(self, hw, root, www, port=80, captive=True):
        self.hw = hw
        self.www = www
        self.captive = captive
        self.store = Store(root)
        self.s = dict(DEFAULT_SETTINGS)
        self.s.update(clean(self.store.load('settings', {}), SETTINGS_SCHEMA))
        self.ch = self.load_channels(self.store.load('channels', None))
        self.profiles = self.store.load('profiles', {})
        self.scenes = self.store.load('scenes', {})
        self.seqs = self.store.load('seqs', {})
        self.presets = self.store.load('presets', {})
        self.seeded = self.store.load('seeded', [])
        for n, f in (('settings', lambda: self.s), ('channels', lambda: self.ch), ('profiles', lambda: self.profiles),
                     ('scenes', lambda: self.scenes), ('seqs', lambda: self.seqs), ('presets', lambda: self.presets),
                     ('seeded', lambda: self.seeded)):
            self.store.register(n, f)
        self.addons = {}
        self.scan_addons()
        self.drv = PCA9685(None)
        self.eng = Engine(self.drv, self.s, self.ch)
        self.eng.oe_hook = lambda on: self.hw.oe(self.s['oe'], on)
        self.srv = Server(self, port)
        self.seq = {'name': '', 'step': 0, 'playing': False}
        self.seq_task = None
        self.last_mark = 0
        self.last_client = ticks_ms()
        self.t0 = ticks_ms()
        self.boot_state()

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
            self.store.mark('profiles')
        if pn in self.seeded:
            self.seeded.remove(pn)
            self.store.mark('seeded')
        del self.addons[aid]
        self.store.flush()
        self.bc(self.lists())
        self.bc({'t': 's', 's': self.s, 'drv': self.drv_status(), 'rb': False})
        self.toast(None, '%s deleted' % a['title'])

    # ---------- load / boot ----------
    def load_channels(self, raw):
        out = []
        for i in range(NCH):
            src = raw[i] if isinstance(raw, list) and i < len(raw) and isinstance(raw[i], dict) else {}
            c = new_channel(src.get('m', 'servo') if src.get('m') in ('servo', 'pwm', 'raw', 'dig') else 'servo')
            c.update(clean(src, CH_SCHEMA))
            c['en'] = bool(src.get('en', False))
            try:
                c['v'] = float(src.get('v', c['c']))
            except (TypeError, ValueError):
                c['v'] = c['c']
            if c['mn'] >= c['mx']:
                c = new_channel(c['m'])
            c['v'] = max(c['mn'], min(c['mx'], c['v']))
            out.append(c)
        return out

    def boot_state(self):
        b = self.s['boot']
        if b == 'profile' and self.s['bootp'] in self.profiles:
            self.apply_profile(self.s['bootp'])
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
    def mark(self, name='channels'):
        self.store.mark(name)
        self.last_mark = ticks_ms()

    def save_now(self, name):
        self.store.mark(name)
        self.store.flush()

    def drv_status(self):
        e = self.eng
        return {'ok': self.drv.present, 'addr': self.s['addr'], 'ps': e.prescale, 'fa': round(e.freq_act, 3),
                'tu': round(e.tick_us, 5), 'sl': self.drv.sleeping, 'err': self.drv.errors}

    def sysinfo(self):
        return {'t': 'sys', 'up': ticks_diff(ticks_ms(), self.t0) // 1000, 'mem': self.hw.mem(),
                'cl': len([c for c in self.srv.clients if c.alive]), 'fs': self.store.free_kb(), 'ip': IP}

    def lists(self):
        return {'t': 'lists', 'scenes': {n: sorted(int(k) for k in sc) for n, sc in self.scenes.items()},
                'seqs': self.seqs, 'profs': sorted(self.profiles), 'bootp': self.s['bootp'], 'boot': self.s['boot'],
                'presets': {'b': BUILTIN_PRESETS, 'u': self.presets}, 'addons': list(self.addons.values())}

    def full(self):
        return {'t': 'full', 'name': NAME, 'ver': VERSION, 's': self.s, 'c': self.ch,
                'cur': [round(x, 1) for x in self.eng.cur], 'master': self.eng.master, 'drv': self.drv_status(),
                'ip': IP}

    def seqmsg(self):
        d = dict(self.seq)
        d['t'] = 'seq'
        return d

    def bc(self, obj, skip=None):
        self.srv.broadcast(obj, skip=skip)

    def bc_ch(self, ids=None):
        if ids is not None and len(ids) == 1:
            self.bc({'t': 'ch', 'i': ids[0], 'c': self.ch[ids[0]]})
        else:
            self.bc({'t': 'chs', 'c': self.ch})

    def toast(self, cl, msg, kind='ok'):
        m = {'t': 'toast', 'm': msg, 'k': kind}
        if cl:
            cl.send(m)
        else:
            self.bc(m)

    # ---------- server callbacks ----------
    async def hello(self, cl):
        cl.send(self.full())
        cl.send(self.lists())
        cl.send(self.seqmsg())
        cl.send(self.sysinfo())

    def client_left(self):
        self.last_client = ticks_ms()

    async def on_msg(self, cl, m):
        h = getattr(self, 'm_' + str(m.get('t', '')), None)
        if h is None:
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
        cl.send(self.full())
        cl.send(self.lists())

    def m_ping(self, cl, m):
        pass

    def m_set(self, cl, m):
        i = int(m['i'])
        if 0 <= i < NCH:
            self.eng.set_value(i, m['v'])
            self.mark()

    def m_setp(self, cl, m):
        for i in self.ids(m):
            self.eng.set_pos(i, m['p'], False)
        self.mark()

    def m_en(self, cl, m):
        self.eng.set_en(self.ids(m), m.get('on', False))
        self.bc({'t': 'ens', 'e': [1 if c['en'] else 0 for c in self.ch]})
        self.mark()

    def m_center(self, cl, m):
        self.eng.center(self.ids(m))
        self.mark()

    def m_cfg(self, cl, m):
        i = int(m['i'])
        if 0 <= i < NCH:
            self.eng.cfg(i, m.get('d', {}))
            self.bc_ch([i])
            self.mark()

    def m_cfgm(self, cl, m):
        ids = self.ids(m)
        for i in ids:
            self.eng.cfg(i, m.get('d', {}))
        self.bc_ch(ids)
        self.mark()

    def m_reset_ch(self, cl, m):
        for i in self.ids(m):
            self.ch[i].clear()
            self.ch[i].update(new_channel())
            self.eng.cur[i] = 1500.0
        self.eng.last = [None] * NCH
        self.bc_ch()
        self.mark()

    def m_sweep(self, cl, m):
        self.eng.sweep(self.ids(m), m.get('on', False), m.get('d'), float(m.get('stag', 0)))
        self.bc_ch()
        self.mark()

    def m_master(self, cl, m):
        self.eng.set_master(m.get('on', True))
        self.bc({'t': 'master', 'on': self.eng.master})
        self.mark('settings')

    def m_estop(self, cl, m):
        self.stop_seq()
        self.eng.estop()
        self.bc_ch()
        self.bc({'t': 'ens', 'e': [0] * NCH})
        self.toast(None, 'EMERGENCY STOP - all outputs off', 'err')
        self.mark()

    def m_esccal(self, cl, m):
        i = int(m['i'])
        if 0 <= i < NCH:
            asyncio.create_task(self.esccal(i))

    async def esccal(self, i):
        c = self.ch[i]
        self.eng.set_en([i], True)
        self.eng.set_value(i, c['mx'], False)
        self.bc({'t': 'ens', 'e': [1 if x['en'] else 0 for x in self.ch]})
        self.toast(None, 'ESC calibration: sending MAX. Power the ESC now (4 s)', 'warn')
        await asyncio.sleep(4)
        self.eng.set_value(i, c['mn'], False)
        self.toast(None, 'ESC calibration: sending MIN (4 s)', 'warn')
        await asyncio.sleep(4)
        self.toast(None, 'ESC calibration finished', 'ok')

    # ---------- driver / settings ----------
    def m_drv(self, cl, m):
        d = clean(m.get('d', {}), SETTINGS_SCHEMA)
        if not d:
            return
        s = self.s
        old = dict(s)
        s.update(d)
        timing = 'freq' in d or 'osc' in d
        if timing:
            self.eng.recalc()
        if any(k in d and d[k] != old[k] for k in HW_KEYS):
            self.hw_init()
        elif any(k in d and d[k] != old[k] for k in CHIP_KEYS):
            self.hw_init()
        elif timing and self.drv.present:
            try:
                self.drv.set_prescale(self.eng.prescale)
                self.eng.write_all()
            except OSError:
                self.drv.present = False
        rb = any(k in d and d[k] != old[k] for k in WIFI_KEYS)
        if 'bootp' in d or 'boot' in d:
            self.bc(self.lists())
        self.bc({'t': 's', 's': s, 'drv': self.drv_status(), 'rb': rb})
        self.mark('settings')
        self.save_now('settings')

    def m_sleep(self, cl, m):
        if self.drv.present:
            self.drv.sleep(m.get('on', False))
            if not m.get('on', False):
                self.eng.write_all()
        self.bc({'t': 's', 's': self.s, 'drv': self.drv_status(), 'rb': False})

    def m_swrst(self, cl, m):
        try:
            self.drv.i2c and self.drv.soft_reset()
        except OSError:
            pass
        self.hw_init()
        self.bc({'t': 's', 's': self.s, 'drv': self.drv_status(), 'rb': False})
        self.toast(cl, 'Software reset sent, driver re-initialised')

    def m_reinit(self, cl, m):
        self.hw_init()
        self.bc({'t': 's', 's': self.s, 'drv': self.drv_status(), 'rb': False})
        self.toast(cl, 'PCA9685 found' if self.drv.present else 'PCA9685 not found', 'ok' if self.drv.present else 'err')

    def m_scan(self, cl, m):
        a = self.drv.scan() if self.drv.i2c else []
        cl.send({'t': 'scan', 'a': a})

    def m_sys(self, cl, m):
        cl.send(self.sysinfo())

    def m_reboot(self, cl, m):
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

    # ---------- scenes / sequences ----------
    def m_scene_save(self, cl, m):
        n = nm(m.get('name', ''))
        if not n:
            return self.toast(cl, 'Give the scene a name', 'err')
        ids = self.ids(m) or None
        self.scenes[n] = self.eng.snapshot(ids)
        self.save_now('scenes')
        self.bc(self.lists())
        self.toast(cl, 'Scene "%s" saved' % n)

    def m_scene_load(self, cl, m):
        sc = self.scenes.get(m.get('name'))
        if sc is None:
            return self.toast(cl, 'Scene not found', 'err')
        self.eng.apply_scene(sc, float(m.get('tr', 0) or 0))
        self.bc({'t': 'ens', 'e': [1 if c['en'] else 0 for c in self.ch]})
        self.mark()

    def m_scene_del(self, cl, m):
        if self.scenes.pop(m.get('name'), None) is not None:
            self.save_now('scenes')
            self.bc(self.lists())

    def m_seq_save(self, cl, m):
        n = nm(m.get('name', ''))
        steps = []
        for st in m.get('steps', [])[:64]:
            steps.append({'s': str(st.get('s', ''))[:24], 't': round(max(0.0, float(st.get('t', 0))), 2),
                          'h': round(max(0.0, float(st.get('h', 1))), 2)})
        if not n or not steps:
            return self.toast(cl, 'Name and at least one step needed', 'err')
        self.seqs[n] = {'steps': steps, 'loop': bool(m.get('loop', False))}
        self.save_now('seqs')
        self.bc(self.lists())
        self.toast(cl, 'Sequence "%s" saved' % n)

    def m_seq_del(self, cl, m):
        if self.seqs.pop(m.get('name'), None) is not None:
            self.save_now('seqs')
            self.bc(self.lists())

    def m_seq_play(self, cl, m):
        n = m.get('name')
        if n in self.seqs:
            self.stop_seq()
            self.seq_task = asyncio.create_task(self.run_seq(n))

    def m_seq_stop(self, cl, m):
        self.stop_seq()

    def stop_seq(self):
        if self.seq_task:
            try:
                self.seq_task.cancel()
            except Exception:
                pass
            self.seq_task = None
        if self.seq['playing']:
            self.seq['playing'] = False
            self.bc(self.seqmsg())

    async def run_seq(self, name):
        seq = self.seqs[name]
        self.seq.update(name=name, step=0, playing=True)
        try:
            while True:
                for k, st in enumerate(seq['steps']):
                    sc = self.scenes.get(st['s'])
                    self.seq['step'] = k
                    self.bc(self.seqmsg())
                    if sc:
                        self.eng.apply_scene(sc, st['t'])
                        self.bc({'t': 'ens', 'e': [1 if c['en'] else 0 for c in self.ch]})
                    await asyncio.sleep(max(0.05, st['t'] + st['h']))
                if not seq.get('loop'):
                    break
        except asyncio.CancelledError:
            pass
        finally:
            self.seq['playing'] = False
            self.bc(self.seqmsg())

    # ---------- profiles / presets ----------
    def apply_profile(self, name):
        self.eng.apply_profile(self.profiles[name])

    def m_prof_save(self, cl, m):
        n = nm(m.get('name', ''))
        if not n:
            return self.toast(cl, 'Give the profile a name', 'err')
        self.profiles[n] = self.eng.profile_snapshot()
        self.save_now('profiles')
        self.bc(self.lists())
        self.toast(cl, 'Profile "%s" saved' % n)

    def m_prof_load(self, cl, m):
        n = m.get('name')
        if n not in self.profiles:
            return self.toast(cl, 'Profile not found', 'err')
        self.apply_profile(n)
        self.hw_init()
        self.bc(self.full())
        self.bc({'t': 'ens', 'e': [1 if c['en'] else 0 for c in self.ch]})
        self.mark()
        self.mark('settings')
        self.toast(None, 'Profile "%s" loaded' % n)

    def m_prof_del(self, cl, m):
        n = m.get('name')
        if self.profiles.pop(n, None) is not None:
            if self.s['bootp'] == n:
                self.s['bootp'] = ''
                self.s['boot'] = 'off'
                self.save_now('settings')
            self.save_now('profiles')
            self.bc(self.lists())

    def m_prof_boot(self, cl, m):
        n = m.get('name') or ''
        if n and n in self.profiles:
            self.s['boot'], self.s['bootp'] = 'profile', n
        else:
            self.s['boot'], self.s['bootp'] = 'off', ''
        self.save_now('settings')
        self.bc(self.lists())
        self.bc({'t': 's', 's': self.s, 'drv': self.drv_status(), 'rb': False})

    def m_preset_save(self, cl, m):
        n = nm(m.get('name', ''))
        i = int(m.get('i', 0))
        if not n or not 0 <= i < NCH:
            return self.toast(cl, 'Give the preset a name', 'err')
        self.presets[n] = self.eng.preset_from(i)
        self.save_now('presets')
        self.bc(self.lists())
        self.toast(cl, 'Preset "%s" saved' % n)

    def m_preset_apply(self, cl, m):
        n = m.get('name')
        p = self.presets.get(n) or BUILTIN_PRESETS.get(n)
        if not p:
            return self.toast(cl, 'Preset not found', 'err')
        ids = self.ids(m)
        self.eng.apply_preset(ids, p)
        for i in ids:
            self.ch[i]['pr'] = n[:24]
        if m.get('freq') and p.get('f'):
            self.m_drv(cl, {'d': {'freq': p['f']}})
        self.bc_ch()
        self.mark()

    def m_preset_del(self, cl, m):
        if self.presets.pop(m.get('name'), None) is not None:
            self.save_now('presets')
            self.bc(self.lists())

    # ---------- backup / restore ----------
    async def export(self, w):
        w.write(('{"app":"%s","ver":"%s"' % (NAME, VERSION)).encode())
        for name, obj in (('settings', self.s), ('channels', self.ch), ('profiles', self.profiles),
                          ('scenes', self.scenes), ('seqs', self.seqs), ('presets', self.presets)):
            w.write(b',"' + name.encode() + b'":')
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
        self.bc(self.full())
        self.bc(self.lists())
        return True, 'imported ' + part

    # ---------- background tasks ----------
    async def engine_loop(self):
        while True:
            try:
                self.eng.tick()
            except Exception as e:
                print('engine:', repr(e))
            await sleep_ms(20)

    async def live_loop(self):
        while True:
            await sleep_ms(66)
            if self.eng.changed:
                self.eng.changed = False
                if self.srv.clients:
                    self.srv.broadcast(json.dumps({'t': 'live', 'c': [round(x, 1) for x in self.eng.cur]}).encode(),
                                       live=True)

    async def house_loop(self):
        n = 0
        while True:
            await sleep_ms(1000)
            n += 1
            try:
                if self.store.dirty and ticks_diff(ticks_ms(), self.last_mark) > 1500:
                    self.store.flush()
                live = [c for c in self.srv.clients if c.alive]
                if live:
                    self.last_client = ticks_ms()
                elif (self.s['fs'] and any(c['en'] for c in self.ch)
                      and ticks_diff(ticks_ms(), self.last_client) > self.s['fs'] * 1000):
                    print('failsafe: no client, outputs off')
                    self.eng.estop()
                    self.mark()
                if not self.drv.present and n % 3 == 0 and self.drv.i2c is not None:
                    if self.drv.probe():
                        self.hw_init()
                        self.bc({'t': 's', 's': self.s, 'drv': self.drv_status(), 'rb': False})
                if n % 5 == 0 and live:
                    self.bc(self.sysinfo())
                if n % 5 == 0:
                    gc.collect()
            except Exception as e:
                print('house:', repr(e))

    async def main(self):
        self.hw.wifi(self.s, NAME)
        self.hw_init()
        await self.srv.start()
        asyncio.create_task(self.engine_loop())
        asyncio.create_task(self.live_loop())
        asyncio.create_task(self.house_loop())
        if self.captive:
            asyncio.create_task(dns_server(IP))
        print('%s v%s ready - Wi-Fi "%s" -> http://%s/' % (NAME, VERSION, NAME, IP))
        while True:
            await sleep_ms(1000)
