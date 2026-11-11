# Profile management for the 16 Channel Servo Tester: which profile is loaded, what was edited since, load / revert /
# unload.  Lives in its own module so that app.py stays small enough to compile on the ESP32 without eating the RAM
# that the Wi-Fi driver needs (a 30 KB app.py made Wi-Fi start fail with "Out of Memory").
# Handlers change state and announce it on the hub; saving and telling the phones is done by the subscribers in app.py.
import gc
from engine import NCH, DEFAULT_SETTINGS, new_channel, CFG_KEYS, DRV_KEYS


def nm(x):
    return str(x).strip()[:24]


class ProfileMixin:
    _pc = None      # cache for prof_status: (profile object, [per-channel tuples of CFG_KEYS values])

    def apply_profile(self, name):
        self.eng.apply_profile(self.profiles[name])
        for i, err in self.eng.bad:        # limits in the profile that break the rule: that channel got its defaults
            self.log('profile "%s" CH%d: invalid limits (%s) - defaults used' % (name, i + 1, err))

    # The board remembers WHICH profile is loaded (settings 'act') and, in flash, the setup that was in place before
    # the first profile took over ('undo'), so a profile can be unloaded again. Only these two things are new state.
    def prof_status(self):
        name = self.s['act']
        out = {'t': 'pstat', 'act': '', 'mod': [], 'dm': False, 'undo': self.store.exists('undo'),
               'boot': self.s['bootp'] if self.s['boot'] == 'profile' else ''}
        p = self.profiles.get(name) if name else None
        if not isinstance(p, dict):
            return out
        out['act'] = name
        try:
            # Normalising the profile (16 fresh channel dicts) cost ~70 ms per call, so it is done once per profile
            # object and cached as plain tuples; profiles are always replaced as whole objects, never edited in place.
            pc = self._pc
            if pc is None or pc[0] is not p:
                pch = p.get('ch', [])
                rows = []
                for i in range(NCH):
                    src = pch[i] if i < len(pch) and isinstance(pch[i], dict) else {}
                    base = new_channel(src.get('m', 'servo'))
                    base.update({k: v for k, v in src.items() if k in base})
                    rows.append(tuple(base.get(k) for k in CFG_KEYS))
                pc = self._pc = (p, rows)
            rows = pc[1]
            for i in range(NCH):
                c = self.ch[i]
                for k, b in zip(CFG_KEYS, rows[i]):
                    a = c.get(k)
                    if a != b and not self.same(a, b):
                        out['mod'].append(i)
                        break
            drv = p.get('drv', {})
            out['dm'] = any(k in drv and not self.same(drv[k], self.s[k]) for k in DRV_KEYS)
        except Exception as e:
            print('prof_status:', repr(e))
        return out

    @staticmethod
    def same(a, b):
        if isinstance(a, (int, float)) and isinstance(b, (int, float)):
            return abs(a - b) < 0.002
        return a == b

    def keep_undo(self):
        try:
            self.store.save('undo', self.eng.profile_snapshot())     # flash only, to spare RAM
        except Exception as e:
            print('undo save failed:', repr(e))
        gc.collect()

    def all_off(self):
        for c in self.ch:
            c['en'] = False
            c['sw'] = False
        self.eng.changed = True

    def after_swap(self, msg):
        """Common tail of load / revert / unload: push the new state to the chip, then let the hub tell everyone."""
        self.hw_init()
        self.eng.last = [None] * NCH
        self.hub.emit('full')
        self.hub.emit('set', False)
        self.hub.emit('prof')
        self.log(msg)
        self.toast(None, msg)

    def m_prof_save(self, cl, m):
        n = nm(m.get('name', ''))
        if not n:
            return self.toast(cl, 'Give the profile a name', 'err')
        self.profiles[n] = self.eng.profile_snapshot()
        self.s['act'] = n                  # the setup on screen is exactly this profile now
        self.save_now('profiles')
        self.hub.emit('set', False)
        self.hub.emit('lists')
        self.log('profile "%s" saved' % n)
        self.toast(cl, 'Profile "%s" saved and active' % n)

    def m_prof_update(self, cl, m):
        n = self.s['act']
        if n not in self.profiles:
            return self.toast(cl, 'No profile is loaded', 'warn')
        self.profiles[n] = self.eng.profile_snapshot()
        self.save_now('profiles')
        self.hub.emit('prof')
        self.log('profile "%s" updated' % n)
        self.toast(cl, 'Profile "%s" updated with your changes' % n)

    def m_prof_load(self, cl, m):
        n = m.get('name')
        if n not in self.profiles:
            return self.toast(cl, 'Profile not found', 'err')
        self.stop_seq()
        if not self.s['act']:
            self.keep_undo()               # first profile since the last unload: remember what was there
        self.all_off()                     # never move servos by surprise: everything starts OFF
        self.apply_profile(n)
        self.all_off()                     # (the profile may itself say ON / sweeping)
        self.s['act'] = n
        self.after_swap('Profile "%s" %s - all outputs are OFF' % (n, 'reverted' if m.get('revert') else 'loaded'))

    def m_prof_revert(self, cl, m):
        if self.s['act'] not in self.profiles:
            return self.toast(cl, 'No profile is loaded', 'warn')
        self.m_prof_load(cl, {'name': self.s['act'], 'revert': True})

    def m_prof_unload(self, cl, m):
        """mode 'restore' = bring back the setup from before the profile, 'defaults' = factory channel defaults,
        'keep' = just detach: the channels stay exactly as they are but no profile is considered loaded."""
        name = self.s['act']
        if not name:
            return self.toast(cl, 'No profile is loaded', 'warn')
        mode = m.get('mode', 'restore')
        self.stop_seq()
        if mode == 'keep':
            self.s['act'] = ''
            self.store.remove('undo')
            self.hub.emit('set', False)
            self.hub.emit('prof')
            return self.toast(None, '"%s" unloaded - channels left as they are' % name)
        self.all_off()
        prev = self.store.load('undo', None) if mode == 'restore' else None
        if isinstance(prev, dict) and prev.get('ch'):
            self.eng.apply_profile(prev)
            msg = '"%s" unloaded - your previous setup is back' % name
        else:
            for i in range(NCH):
                self.ch[i].clear()
                self.ch[i].update(new_channel())
                self.eng.cur[i] = 1500.0
                self.eng.vel[i] = 0.0
            self.s.update({k: DEFAULT_SETTINGS[k] for k in DRV_KEYS})
            self.eng.recalc()
            msg = '"%s" unloaded - all channels reset to defaults' % name
        del prev
        self.all_off()
        self.s['act'] = ''
        self.store.remove('undo')
        gc.collect()
        self.after_swap(msg)

    def m_prof_del(self, cl, m):
        n = m.get('name')
        if self.profiles.pop(n, None) is not None:
            if self.s['bootp'] == n:
                self.s['bootp'] = ''
                self.s['boot'] = 'off'
            if self.s['act'] == n:
                self.s['act'] = ''         # the channels keep their values, but no profile is loaded any more
                self.store.remove('undo')
            self.save_now('profiles')
            self.hub.emit('set', False)
            self.hub.emit('lists')
            self.hub.emit('prof')

    def m_prof_boot(self, cl, m):
        n = m.get('name') or ''
        if n and n in self.profiles:
            self.s['boot'], self.s['bootp'] = 'profile', n
        else:
            self.s['boot'], self.s['bootp'] = 'off', ''
        self.hub.emit('set', False)
        self.hub.emit('lists')
        self.hub.emit('prof')
