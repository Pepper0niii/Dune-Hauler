# v3.8: record the arm's moves with the pad and play them back. Each recording is its own small file /data/rec<N>.json
# (the same atomic save as every setting); only the one that is playing is held in RAM.
#   file: {"n": "Rec 3", "j": [1, 2], "d": [t, v1, v2,  t, v1, v2, ...]}   one row per kept point, the arm joints
#   j = the channels, t = 10 ms since the previous point, v = value x10 as the CHANGE since the previous point
#   (the first row is the starting pose, absolute): a pause is just a long t, and a file stays a few hundred bytes.
# Recording: Record button = start (rumble, the pose is point 1) / stop (saved as the next "Rec N").
# Playing: the joints ease to the first pose, then replay with the original timing; every pulse still goes through
# eng.set_value (limits). Stops on: a Play button, E-STOP, controller lost, joint off, calibration, end, or the cap.
import os, gc
from array import array
from util import ticks_ms, ticks_diff

SAMPLE_MS = 100            # a changed pose is kept at most every 100 ms
MAX_PTS = 400              # the cap per recording ...
MAX_MS = 300000            # ... or 5 minutes: it ends with a long rumble and is saved
RESERVE = 24576            # bytes of flash always left for the settings and their backup copies
BLOCK = 4096               # LittleFS block: a small file still takes one
MAX_FILE = 12288           # worst case file (cap, 3 joints) rounded up to blocks: needed free to START a recording
NAME_MAX = 24


def free_bytes(root):
    try:
        s = os.statvfs(root)
        return s[0] * s[3]
    except Exception:
        return 1 << 30


class RecMixin:
    recs = None            # {N: [name, bytes, seconds]}
    rr = None              # the recorder: m '' | 'rec' | 'ease' | 'play'

    def rec_init(self):
        self.rr = {'m': '', 'n': 0, 'name': ''}
        self.recs = {}
        root = self.store.root
        try:
            files = os.listdir(root)
        except OSError:
            files = []
        for f in files:
            if f.startswith('rec') and f.endswith('.json.tmp'):
                try:
                    os.remove(root + '/' + f)             # a power cut during a save leaves this behind
                except OSError:
                    pass
            elif f.startswith('rec') and f.endswith('.json') and f[3:-5].isdigit():
                n = int(f[3:-5])
                o = self.store.load('rec%d' % n, None)
                if self.rec_ok(o):
                    self.recs[n] = [o['n'], self.rec_size(n), self.rec_secs(o)]
                if 'rec%d' % n in self.store.restored:       # (loaded from its .bak: not a setting that app.py rewrites)
                    self.store.restored.remove('rec%d' % n)
                del o
        gc.collect()
        bm = self.pad['bm']                                # assignments of recordings that are gone
        gone = [b for b, f in bm.items() if f[0] == 'p' and f[1:].isdigit() and int(f[1:]) not in self.recs]
        if gone:
            self.pad['bm'] = {b: f for b, f in bm.items() if b not in gone}

    @staticmethod
    def rec_ok(o):
        if not (isinstance(o, dict) and isinstance(o.get('n'), str) and isinstance(o.get('j'), list)
                and isinstance(o.get('d'), list)):
            return False
        j, d = o['j'], o['d']
        w = len(j) + 1
        return (0 < len(j) <= 3 and all(type(x) is int and 0 <= x < 16 for x in j) and len(set(j)) == len(j)
                and len(d) % w == 0 and len(d) >= 2 * w and all(type(x) is int for x in d))

    @staticmethod
    def rec_secs(o):
        w = len(o['j']) + 1
        return sum(o['d'][0::w]) / 100.0

    def rec_size(self, n):
        try:
            return os.stat(self.store.path('rec%d' % n))[6]
        except OSError:
            return 0

    def rec_free(self):
        return free_bytes(self.store.root)

    def rec_joints(self):
        out = []
        for i in (self.pad['ls'], self.pad['tr'], self.pad['rs']):
            if 0 <= i < len(self.ch) and i not in out:
                out.append(i)
        return out

    # ---------- status for the phone ----------
    def rec_status(self):
        r, st = self.rr, self.pst
        if r['m']:                                         # (only while it runs: the idle status message stays as small as before)
            st['rec'], st['rn'] = 'REC' if r['m'] == 'rec' else 'PLAY', r['name']
        else:
            st.pop('rec', None)
            st.pop('rn', None)
        self.bc(self.pad_msg())

    def rec_msg(self):
        return {'t': 'recs', 'l': [[n, v[0], v[1], v[2]] for n, v in sorted(self.recs.items())],
                'free': self.rec_free(), 'res': RESERVE}

    def rec_changed(self):
        self.bcl(self.rec_msg)
        self.bcl(self.padfn_msg)

    # ---------- buttons ----------
    def rec_toggle(self, now):
        r = self.rr
        if r['m'] == 'rec':
            return self.rec_save(now)
        if r['m']:
            return self.pad_rumble(300, 120)             # playing: Record does nothing
        ids = self.rec_joints()
        if not ids or not self.rec_armed(ids):
            self.toast(None, 'Record: switch the joints on first (SHARE 1 s)', 'warn')
            return self.pad_rumble(300, 120)
        if self.rec_free() < RESERVE + MAX_FILE:
            self.toast(None, 'Not enough flash space left for a new recording', 'err')
            return self.pad_rumble(500, 120)
        n = max(self.recs) + 1 if self.recs else 1
        r.update(m='rec', n=n, name='Rec %d' % n, j=ids, t0=now, tl=0, t=array('i'), v=array('i'))
        self.rec_add(0)
        self.log('recording %s started' % r['name'])
        self.toast(None, 'REC %s' % r['name'])
        self.pad_rumble(100, 180)
        self.rec_status()

    def rec_armed(self, ids):
        return bool(self.eng.master and not self.cal and all(self.pad_ok(i) for i in ids))

    def rec_vals(self, ids):
        return [int(round(self.ch[i]['v'] * 10)) for i in ids]

    def rec_add(self, t):
        # keep the pose of time t. After a pause the old pose is first held until just before the move, so the
        # replay stays still for as long as the arm did and does not drift through the pause.
        r = self.rr
        nj = len(r['j'])
        vals = self.rec_vals(r['j'])
        if r['t'] and t - r['tl'] > 2 * SAMPLE_MS and list(r['v'][-nj:]) != vals:
            r['t'].append(t - 20)
            r['v'].extend(r['v'][-nj:])
        r['t'].append(t)
        r['v'].extend(array('i', vals))
        r['tl'] = t

    def rec_save(self, now, capped=False):
        r = self.rr
        ids, nj = r['j'], len(r['j'])
        t = ticks_diff(now, r['t0'])
        if list(r['v'][-nj:]) != self.rec_vals(ids) or t - r['tl'] >= 10:
            self.rec_add(t)                                # the last pose, and the pause after the last move
        npts, name, n = len(r['t']), r['name'], r['n']
        moved = any(r['v'][k] != r['v'][k % nj] for k in range(len(r['v'])))
        if not moved:
            self.rec_end()
            self.toast(None, '%s: nothing moved - not saved' % name, 'warn')
            return self.pad_rumble(300, 120)
        if self.rec_free() < RESERVE + BLOCK * (len(r['v']) * 7 // BLOCK + 2):
            self.rec_end()
            self.toast(None, 'Not enough flash space: %s NOT saved, the old recordings are untouched' % name, 'err')
            return self.pad_rumble(500, 120)
        d, prev, pt = [], [0] * nj, 0
        for k in range(npts):
            tt = (r['t'][k] + 5) // 10                     # 10 ms units, rounded from the total so it never drifts
            d.append(tt - pt)
            pt = tt
            for q in range(nj):
                x = r['v'][k * nj + q]
                d.append(x - prev[q])
                prev[q] = x
        obj = {'n': name, 'j': ids, 'd': d}
        secs = pt / 100.0
        self.rec_end()
        try:
            self.store.save('rec%d' % n, obj)
        except Exception as e:
            try:
                os.remove(self.store.path('rec%d' % n) + '.tmp')
            except OSError:
                pass
            self.toast(None, 'Could not save %s (%r): the old recordings are untouched' % (name, e), 'err')
            return self.pad_rumble(500, 120)
        del obj, d
        self.recs[n] = [name, self.rec_size(n), secs]
        gc.collect()
        self.log('recording %s saved: %d points, %.1f s, %d bytes' % (name, npts, secs, self.recs[n][1]))
        self.toast(None, '%s saved (%d points, %.1f s)%s' % (name, npts, secs, ' - length limit reached' if capped else ''))
        self.pad_rumble(500 if capped else 250, 255 if capped else 200)
        self.rec_changed()

    def rec_end(self):
        r = self.rr
        r.clear()
        r.update(m='', n=0, name='')
        gc.collect()
        self.rec_status()

    # ---------- play ----------
    def rec_play(self, n, now):
        r = self.rr
        if r['m'] in ('ease', 'play'):
            return self.rec_stop('stopped')               # any Play button while playing stops it
        if r['m']:
            return self.pad_rumble(300, 120)
        k, st = self.pk, self.pst
        if n not in self.recs or not st['con'] or k['lost'] or k['stopped']:
            self.toast(None, 'Play: no such recording, or the controller is not connected', 'warn')
            return self.pad_rumble(300, 120)
        o = self.store.load('rec%d' % n, None)
        if not self.rec_ok(o):
            self.toast(None, 'Play: that recording is damaged', 'err')
            return self.pad_rumble(300, 120)
        ids = o['j']
        if not self.rec_armed(ids):
            self.toast(None, 'Play: switch the joints on first (SHARE 1 s)', 'warn')
            return self.pad_rumble(300, 120)
        w = len(ids) + 1
        d = o['d']
        t, v, tt = array('i'), array('i'), 0
        prev = [0] * len(ids)
        for q in range(0, len(d), w):
            tt += d[q] * 10
            t.append(tt)
            for j in range(len(ids)):
                prev[j] += d[q + 1 + j]
                v.append(prev[j])
        name = o['n']
        del o, d
        gc.collect()
        r.update(m='ease', n=n, name=name, j=ids, t=t, v=v, k=0)
        self.log('playing %s' % name)
        self.pad_rumble(100, 180)
        self.rec_status()

    def rec_stop(self, why):
        r = self.rr
        if not r['m']:
            return
        was, name = r['m'], r['name']
        self.rec_end()
        self.log('%s %s: %s' % ('recording' if was == 'rec' else 'playback', name, why))
        self.pad_rumble(250, 200)
        if was == 'rec':
            self.toast(None, '%s cancelled (%s), not saved' % (name, why), 'warn')

    def rec_step(self, now, dt):
        # called every pad step (also while the controller is gone, so the bad cases are noticed)
        r = self.rr
        m = r['m']
        if not m:
            return
        k, st = self.pk, self.pst
        if not st['con'] or k['lost'] or k['stopped'] or self.cal or not self.rec_armed(r['j']):
            return self.rec_stop('E-STOP, controller lost, or a joint is off')
        if m == 'rec':
            t = ticks_diff(now, r['t0'])
            if t - r['tl'] >= SAMPLE_MS and list(r['v'][-len(r['j']):]) != self.rec_vals(r['j']):
                self.rec_add(t)
            if len(r['t']) >= MAX_PTS or t >= MAX_MS:
                self.rec_save(now, True)
            return
        nj = len(r['j'])
        moved = False
        if m == 'ease':                                    # glide to the first pose at the HOME speed, no jump
            done = True
            for q, i in enumerate(r['j']):
                tgt = self.eng.clampv(i, r['v'][q] / 10.0)
                c = self.ch[i]
                nv = self.pad_toward(i, c['v'], tgt, (c['mx'] - c['mn']) / self.pad['hs'] * dt)
                if nv != c['v']:
                    self.eng.set_value(i, nv, False)
                    moved = True
                done = done and nv == tgt
            if done:
                r['m'], r['t0'] = 'play', now
        else:
            e = ticks_diff(now, r['t0'])
            t, v, kk = r['t'], r['v'], r['k']
            last = len(t) - 1
            while kk < last and t[kk + 1] <= e:
                kk += 1
            r['k'] = kk
            for q, i in enumerate(r['j']):
                a = v[kk * nj + q]
                if kk < last:
                    a += (v[(kk + 1) * nj + q] - a) * (e - t[kk]) / (t[kk + 1] - t[kk]) if t[kk + 1] > t[kk] else 0
                old = self.ch[i]['v']
                self.eng.set_value(i, a / 10.0, False)
                moved = moved or self.ch[i]['v'] != old
            if e >= t[last]:
                self.rec_stop('finished')
        if moved:
            self.last_act = now
            self.hub.emit('val')

    # ---------- phone messages ----------
    def rec_num(self, m):
        n = m.get('id')
        return n if type(n) is int and n in self.recs else 0

    def m_rec_ren(self, cl, m):
        n, name = self.rec_num(m), str(m.get('n', '')).strip()[:NAME_MAX]
        if not n or not name:
            return self.toast(cl, 'Give the recording a name', 'err')
        o = self.store.load('rec%d' % n, None)
        if not self.rec_ok(o):
            return self.toast(cl, 'That recording is damaged', 'err')
        o['n'] = name
        try:
            self.store.save('rec%d' % n, o)
        except Exception as e:
            return self.toast(cl, 'Could not rename (%r): nothing changed' % e, 'err')
        try:
            os.remove(self.store.path('rec%d' % n) + '.bak')   # no second copy of a file that is not a setting
        except OSError:
            pass
        del o
        self.recs[n][0] = name
        self.recs[n][1] = self.rec_size(n)
        self.rec_changed()

    def m_rec_del(self, cl, m):
        n = self.rec_num(m)
        if not n:
            return
        if self.rr['m'] and self.rr['n'] == n:
            self.rec_stop('deleted')
        self.store.remove('rec%d' % n)
        name = self.recs.pop(n)[0]
        f = 'p%d' % n
        if f in list(self.pad['bm'].values()):
            self.pad['bm'] = {b: x for b, x in self.pad['bm'].items() if x != f}
            self.save_now('pad')
        self.toast(None, '%s deleted' % name)
        self.rec_changed()

    def m_rec_play(self, cl, m):
        n = self.rec_num(m)
        if n:
            self.rec_play(n, self.pk.get('now') or ticks_ms())
