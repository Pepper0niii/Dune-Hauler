# The "keep it alive and safe" half of the app (kept out of app.py so every module stays small):
#   - event log: the last things that happened, shown live in the page (Driver tab > Event log)
#   - one-second housekeeping: save settings, failsafe, idle auto-off, driver chip recovery, Wi-Fi hotspot self-heal,
#     low-memory protection, watchdog feed
#   - hardware E-STOP button (the BOOT button by default)
import gc
from util import asyncio, sleep_ms, ticks_ms, ticks_diff, ticks_add

LOG_MAX = 30
LOW_MEM = 14000         # bytes of free Python RAM below which the live stream pauses (v3.1)
CRIT_MEM = 6000         # v3.1: ... and below which the oldest phone connection is dropped (was LOW_MEM: since the
                        # heap may not grow into the Wi-Fi memory any more, 8-14 KB free is normal with 2 phones)
MEM_EVERY = 10          # seconds between [mem] lines on the serial console
LOW_IDF = 8000          # v2: bytes of free Wi-Fi / network (ESP-IDF) memory below which the same happens


class GuardMixin:
    min_mem = 1 << 30
    min_idf = 1 << 30
    drv_seen = None

    # ---------- event log ----------
    def log(self, msg):
        msg = str(msg)[:90]
        print('[log]', msg)
        up = ticks_diff(ticks_ms(), self.t0) // 1000
        self.logs.append((up, msg))
        if len(self.logs) > LOG_MAX:
            self.logs.pop(0)
        srv = getattr(self, 'srv', None)
        if srv and srv.clients:
            self.bc({'t': 'log', 'l': [up, msg]})

    def n_clients(self):
        return len([c for c in self.srv.clients if c.alive])

    def client_joined(self):
        self.hub.emit('clients')
        self.log('phone connected (%d now)' % self.n_clients())

    def client_left(self):
        self.last_client = ticks_ms()
        self.hub.emit('clients')
        self.log('phone left (%d now)' % self.n_clients())

    # ---------- emergency stop (phone, hardware button, failsafe, idle) ----------
    def do_estop(self, why):
        self.stop_seq()
        self.eng.estop()
        self.hub.emit('ch')
        self.hub.emit('ens')
        self.log('E-STOP: ' + why)
        self.toast(None, 'EMERGENCY STOP (%s) - all outputs off' % why, 'err')

    async def button_task(self):
        pin = self.s['btn']
        f = getattr(self.hw, 'button', None)
        p = f(pin) if f and pin >= 0 else None
        if p is None:
            return
        was = 1
        while True:                             # 20 reads a second of one pin: negligible, and it can't be missed
            v = p.value()
            if v == 0 and was == 1:
                self.do_estop('button')
            was = v
            await sleep_ms(50)

    # ---------- supervisor: a background task that crashes is logged and restarted ----------
    async def keep(self, fn):
        while True:
            try:
                await fn()
                return
            except Exception as e:
                self.log('task %s crashed: %r' % (getattr(fn, '__name__', '?'), e))
                await sleep_ms(1000)

    # ---------- once-a-second housekeeping ----------
    async def house_loop(self):
        n = 0
        while True:
            await sleep_ms(1000)
            n += 1
            try:
                self.guard_tick(n)
            except Exception as e:
                print('house:', repr(e))

    def guard_tick(self, n):
        hw = self.hw
        now = ticks_ms()
        f = getattr(hw, 'feed', None)
        if f:
            f()                                         # tell the watchdog the main loop is alive
        if self.store.dirty and ticks_diff(now, self.last_mark) > 1500:
            self.store.flush()
        s = self.s
        anyon = any(c['en'] for c in self.ch)
        if any(c.alive for c in self.srv.clients):
            self.last_client = now
        elif s['fs'] and anyon and ticks_diff(now, self.last_client) > s['fs'] * 1000:
            self.do_estop('failsafe: no phone for %d s' % s['fs'])
            anyon = False
        if s['idle'] and anyon and ticks_diff(now, self.last_act) > s['idle'] * 60000:
            self.do_estop('idle for %d min' % s['idle'])
        wl = hw.stations() if hasattr(hw, 'stations') else 0
        if wl != self.wifi_n:
            self.wifi_n = wl
            self.hub.emit('clients')
        if n % 3 == 0 and not self.drv.present and self.drv.i2c is not None and self.drv.probe():
            self.hw_init()
        if self.drv.present != self.drv_seen:           # chip appeared / vanished (cable, brown-out ...)
            if self.drv_seen is not None:
                self.log('PCA9685 %s' % ('found' if self.drv.present else 'LOST'))
            self.drv_seen = self.drv.present
            self.hub.emit('drv')
        m = hw.mem()
        if m < self.min_mem:
            self.min_mem = m
        if m < LOW_MEM:
            gc.collect()
            m = hw.mem()
            if m < LOW_MEM:
                self.srv.calm = ticks_add(now, 3000)    # first: 3 s without the live position stream
            if m < CRIT_MEM and len(self.srv.clients) > 1:
                self.srv.clients[0].alive = False       # its task closes the socket and frees the RAM
                self.log('low memory (%d KB): dropped the oldest phone' % (m // 1024))
        # v2: the other memory - Wi-Fi, sockets and I2C live in the ESP-IDF heap, which the Python heap borrows from
        # when it grows. A collection hands empty borrowed blocks back; if that is still not enough, drop a phone.
        idf = getattr(hw, 'idf', None)
        if idf:
            k = idf()
            if k < self.min_idf:
                self.min_idf = k
            if k < LOW_IDF:
                gc.collect()
                k = idf()
                if k < LOW_IDF:
                    # v3.1: also with one phone - pause the live position stream (15 messages/s) for 3 s so Wi-Fi
                    # can empty its buffers instead of running out completely
                    self.srv.calm = ticks_add(now, 3000)
                if k < LOW_IDF and len(self.srv.clients) > 1:
                    self.srv.clients[0].alive = False
                    self.log('low network memory (%d KB): dropped the oldest phone' % (k // 1024))
        if n % 5 == 0:
            ok = getattr(hw, 'ap_ok', None)
            if ok and not ok():
                hw.wifi(s, self.name)
                self.log('Wi-Fi hotspot was down: restarted')
            if any(c.alive for c in self.srv.clients):
                self.bc(self.sysinfo())
            gc.collect()
        if n % MEM_EVERY == 5:                          # a line on the USB serial console (diagnostics)
            k = idf() if idf else -1
            gc.collect()
            used = gc.mem_alloc() if hasattr(gc, 'mem_alloc') else 0       # (the PC simulator has no gc.mem_alloc)
            free = hw.mem()
            lg = hw.idf_largest() if hasattr(hw, 'idf_largest') else -1
            print('[mem] python live %d / heap %d KB, network free %d KB (largest block %d), lowest seen %d / %d KB, '
                  'phones %d' % (used // 1024, (used + free) // 1024, k // 1024, lg // 1024,
                                 self.min_mem // 1024 if self.min_mem < (1 << 29) else -1,
                                 self.min_idf // 1024 if self.min_idf < (1 << 29) else -1, len(self.srv.clients)))
        if n == 30:
            h = getattr(hw, 'healthy', None)            # 30 s without crashing: forget earlier crashes
            if h:
                h()
