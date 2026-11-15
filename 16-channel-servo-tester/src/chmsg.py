# 16 Channel Servo Tester - message handlers for channels, limits, scenes, sequences and presets (ChannelMixin).
# Split out of app.py in v2.0.0 so every module stays small enough to compile on the ESP32.
# LIMITS: min / home / max change ONLY through m_lim -> limits.set_limits (by field name, all-or-nothing, saved at once).
import gc
from util import asyncio
from engine import NCH, new_channel, BUILTIN_PRESETS
import limits


def nm(x):
    return str(x).strip()[:24]


def chan_id(x):
    i = limits.to_int(x)
    return i if i is not None and 0 <= i < NCH else None


class ChannelMixin:
    # ---------- limits: the only way min / home / max change ----------
    def change_limits(self, i, d, factory=False):
        """Validate, apply and SAVE a limits change for channel i. All or nothing: if the change breaks the rule, or
        the save to flash fails, the channel keeps its old values. Returns (ok, message)."""
        c = self.ch[i]
        old = limits.current(c)
        oldv = c['v']
        res = [False, '']

        def change():
            res[0], res[1] = limits.set_limits(c, d, factory)
        # v3.2: with Reverse on, the output is mirrored around Home - a new Home moved every position of the joint
        # (team: "the whole servo changes"). keep_still keeps the real output where it is.
        if c['rv'] and isinstance(d, dict) and 'c' in d:
            self.eng.keep_still(i, change)
        else:
            change()
        ok, msg = res
        if not ok:
            return False, msg
        try:
            self.store.save('channels', self.store.src['channels']())   # (calib.py swaps this source while calibrating)
        except Exception as e:
            for k in limits.ALL:
                c[k] = old[k]
            c['v'] = oldv
            return False, 'Could not save to flash (%s) - nothing changed' % e
        self.eng.cur[i] = min(max(self.eng.cur[i], c['mn']), c['mx'])
        self.eng.last[i] = None
        self.hub.emit('ch', [i])
        return True, ''

    def m_lim(self, cl, m):
        """{t:'lim', i, d:{mn|c|mx: whole number}, q} -> reply {t:'limr', q, i, ok, e, v:{stored limits}}"""
        i = chan_id(m.get('i'))
        r = {'t': 'limr', 'q': m.get('q'), 'i': i, 'ok': False, 'e': ''}
        if i is None:
            r['e'] = 'Unknown channel'
        else:
            r['ok'], r['e'] = self.change_limits(i, m.get('d'))
            r['v'] = limits.current(self.ch[i])
            if r['ok']:
                self.log('CH%d limits: min %d home %d max %d' % (i + 1, r['v']['mn'], r['v']['c'], r['v']['mx']))
        cl.send(r)

    # ---------- channel control ----------
    def m_set(self, cl, m):
        i = chan_id(m.get('i'))
        if i is not None:
            self.eng.set_value(i, m['v'])
            self.hub.emit('val')

    def m_setp(self, cl, m):
        for i in self.ids(m):
            self.eng.set_pos(i, m['p'], False)
        self.hub.emit('val')

    def m_en(self, cl, m):
        self.eng.set_en(self.ids(m), m.get('on', False))
        self.hub.emit('ens')

    def m_center(self, cl, m):
        self.eng.center(self.ids(m))
        self.hub.emit('val')

    def m_cfg(self, cl, m):
        i = chan_id(m.get('i'))
        if i is not None:
            self.eng.cfg(i, m.get('d', {}))
            self.hub.emit('ch', [i])

    def m_cfgm(self, cl, m):
        ids = self.ids(m)
        for i in ids:
            self.eng.cfg(i, m.get('d', {}))
        self.hub.emit('ch', ids)

    def m_reset_ch(self, cl, m):
        for i in self.ids(m):
            self.ch[i].clear()
            self.ch[i].update(new_channel())
            self.eng.cur[i] = 1500.0
        self.eng.last = [None] * NCH
        self.hub.emit('ch')

    def m_sweep(self, cl, m):
        self.eng.sweep(self.ids(m), m.get('on', False), m.get('d'), float(m.get('stag', 0)))
        self.hub.emit('ch')

    def m_master(self, cl, m):
        self.eng.set_master(m.get('on', True))
        self.log('outputs master %s' % ('ON' if self.eng.master else 'OFF'))
        self.hub.emit('master')

    def m_estop(self, cl, m):
        self.do_estop('phone')

    def m_esccal(self, cl, m):
        i = chan_id(m.get('i'))
        if i is not None:
            asyncio.create_task(self.esccal(i))

    async def esccal(self, i):
        c = self.ch[i]
        self.eng.set_en([i], True)
        self.eng.set_value(i, c['mx'], False)
        self.hub.emit('ens')
        self.toast(None, 'ESC calibration: sending MAX. Power the ESC now (4 s)', 'warn')
        await asyncio.sleep(4)
        self.eng.set_value(i, c['mn'], False)
        self.hub.emit('val')
        self.toast(None, 'ESC calibration: sending MIN (4 s)', 'warn')
        await asyncio.sleep(4)
        self.toast(None, 'ESC calibration finished', 'ok')

    def seqmsg(self):
        d = dict(self.seq)
        d['t'] = 'seq'
        return d

    # ---------- scenes / sequences ----------
    def m_scene_save(self, cl, m):
        n = nm(m.get('name', ''))
        if not n:
            return self.toast(cl, 'Give the scene a name', 'err')
        ids = self.ids(m) or None
        self.scenes[n] = self.eng.snapshot(ids)
        self.save_now('scenes')
        self.hub.emit('lists')
        self.toast(cl, 'Scene "%s" saved' % n)

    def m_scene_load(self, cl, m):
        sc = self.scenes.get(m.get('name'))
        if sc is None:
            return self.toast(cl, 'Scene not found', 'err')
        self.eng.apply_scene(sc, float(m.get('tr', 0) or 0))
        self.hub.emit('ens')
        self.hub.emit('val')

    def m_scene_del(self, cl, m):
        if self.scenes.pop(m.get('name'), None) is not None:
            self.save_now('scenes')
            self.hub.emit('lists')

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
        self.hub.emit('lists')
        self.toast(cl, 'Sequence "%s" saved' % n)

    def m_seq_del(self, cl, m):
        if self.seqs.pop(m.get('name'), None) is not None:
            self.save_now('seqs')
            self.hub.emit('lists')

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
        self.log('sequence "%s" started' % name)
        try:
            while True:
                for k, st in enumerate(seq['steps']):
                    sc = self.scenes.get(st['s'])
                    self.seq['step'] = k
                    self.bc(self.seqmsg())
                    if sc:
                        self.eng.apply_scene(sc, st['t'])
                        self.hub.emit('ens')
                        self.hub.emit('val')
                    await asyncio.sleep(max(0.05, st['t'] + st['h']))
                if not seq.get('loop'):
                    break
        except asyncio.CancelledError:
            pass
        finally:
            self.seq['playing'] = False
            self.bc(self.seqmsg())

    # ---------- presets ----------
    def m_preset_save(self, cl, m):
        n = nm(m.get('name', ''))
        i = chan_id(m.get('i', 0))
        if not n or i is None:
            return self.toast(cl, 'Give the preset a name', 'err')
        self.presets[n] = self.eng.preset_from(i)
        self.save_now('presets')
        self.hub.emit('lists')
        self.toast(cl, 'Preset "%s" saved' % n)

    def m_preset_apply(self, cl, m):
        n = m.get('name')
        p = self.presets.get(n) or BUILTIN_PRESETS.get(n)
        if not p:
            return self.toast(cl, 'Preset not found', 'err')
        ids = self.ids(m)
        bad = self.eng.apply_preset(ids, p)
        if bad:
            self.toast(cl, 'Preset limits not applied on %s: %s' % (', '.join('CH%d' % (i + 1) for i, _ in bad), bad[0][1]), 'err')
        for i in ids:
            self.ch[i]['pr'] = n[:24]
        if m.get('freq') and p.get('f'):
            self.m_drv(cl, {'d': {'freq': p['f']}})
        self.hub.emit('ch')

    def m_preset_del(self, cl, m):
        if self.presets.pop(m.get('name'), None) is not None:
            self.save_now('presets')
            self.hub.emit('lists')

