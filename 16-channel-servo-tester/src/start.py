# 16 Channel Servo Tester - start-up code (hardware glue, Wi-Fi, watchdog, crash counter), started by main.py.
# v2: this lives in start.py (compiled to .mpy, in the ROMFS flash partition) so NOTHING is compiled on the board at
# boot: compiling main.py's 9 KB of source at every start pushed the Python heap into the Wi-Fi memory.
import gc, sys, json, time
import machine, network


def mount_rom():
    # v2: the app's compiled modules live in the "romfs" flash partition (firmware/ESP32_SERVO_TESTER, deployed with
    # tools\deploy.ps1) and run from flash in place: about 60 KB less RAM than loading them into the Python heap.
    # Without that firmware / partition, the modules are loaded from the file system as before.
    import os
    try:
        os.stat('/rom/app.mpy')            # the firmware mounts /rom by itself at start-up
    except OSError:
        try:
            import vfs
            vfs.mount(vfs.VfsRom(vfs.rom_ioctl(2, 0)), '/rom')
            os.stat('/rom/app.mpy')
        except Exception as e:
            print('romfs not used (%r): loading the app from the file system' % e)
            return False
    if '/rom' in sys.path:
        sys.path.remove('/rom')
    sys.path.insert(0, '/rom')             # the code in flash wins over any stray copy on the file system
    print('app code runs from flash (romfs)')
    return True


ROM = mount_rom()
from util import asyncio

CRASH = '/data/crash.json'     # {"n": crashes in a row, "e": last error}: 3 in a row = safe mode on the next start
WATCHDOG_S = 20                # no sign of life from the main loop for this long = reboot
RESET_NAMES = {machine.PWRON_RESET: 'power on', machine.HARD_RESET: 'reset button', machine.WDT_RESET: 'watchdog',
               machine.SOFT_RESET: 'soft reset', machine.DEEPSLEEP_RESET: 'wake'}


class Hw:
    """ESP32 hardware glue used by app.App."""
    _lp = {}
    _wcfg = None
    fed = 0
    timer = None

    def i2c(self, sda, scl, freq):
        return machine.I2C(0, scl=machine.Pin(scl), sda=machine.Pin(sda), freq=freq)

    def oe(self, pin, on):
        # PCA9685 OE is active-low: LOW = outputs enabled, HIGH = outputs high-impedance
        if pin >= 0:
            machine.Pin(pin, machine.Pin.OUT).value(0 if on else 1)

    def wifi(self, s, ssid):
        # v2 security: own hotspot only, WPA2 always (no open network), at most 3 phones, and the station interface
        # is switched off so the board never joins a home network.
        pw = s['pw'] if 8 <= len(s['pw']) <= 63 else 'servotester'
        cfg = (ssid, s['wch'], bool(s['hide']), pw)
        ap = network.WLAN(network.AP_IF)
        if self._wcfg == cfg and ap.active():
            return                         # already up with this setup (started early in run(), before the app loads)
        self._wcfg = cfg
        try:
            network.WLAN(network.STA_IF).active(False)
        except Exception:
            pass
        ap.active(False)
        ap.active(True)
        kw = dict(essid=ssid, channel=s['wch'], hidden=bool(s['hide']), authmode=network.AUTH_WPA2_PSK, password=pw)
        try:
            kw['max_clients'] = 3
            ap.config(**kw)
        except (ValueError, OSError):
            kw.pop('max_clients', None)
            ap.config(**kw)
        ap.ifconfig(('192.168.4.1', '255.255.255.0', '192.168.4.1', '192.168.4.1'))
        try:
            network.hostname('servo-tester')
        except Exception:
            pass

    def ap_ok(self):
        return network.WLAN(network.AP_IF).active()

    def led(self, pin, on):
        # status LED: D2 = GPIO2 on most ESP32 dev boards (active-high)
        p = self._lp.get(pin)
        if p is None:
            p = self._lp[pin] = machine.Pin(pin, machine.Pin.OUT)
        p.value(1 if on else 0)

    def button(self, pin):
        # hardware E-STOP button (BOOT = GPIO0 on most boards), read by the app a few times a second.
        # (A pin interrupt on GPIO0 crashed the event loop on this board whenever the USB serial line moved.)
        try:
            return machine.Pin(pin, machine.Pin.IN, machine.Pin.PULL_UP)
        except Exception as e:
            print('button unavailable:', repr(e))

    def stations(self):
        # number of phones/computers joined to the hotspot
        try:
            return len(network.WLAN(network.AP_IF).status('stations'))
        except Exception:
            return 0

    def mem(self):
        return gc.mem_free()

    def idf(self):
        # free ESP-IDF heap (Wi-Fi, sockets, I2C): read by the memory guard once a second
        try:
            import esp32
            return sum(x[1] for x in esp32.idf_heap_info(esp32.HEAP_DATA))
        except Exception:
            return 1 << 20

    def idf_largest(self):
        # largest single free block of the ESP-IDF heap (Wi-Fi needs contiguous buffers; diagnostics only)
        try:
            import esp32
            return max(x[2] for x in esp32.idf_heap_info(esp32.HEAP_DATA))
        except Exception:
            return -1

    def reboot(self):
        machine.reset()

    def reset_cause(self):
        return RESET_NAMES.get(machine.reset_cause(), '')

    # ---------- watchdog ----------
    # A timer (not the hardware WDT, which would also reset the board while you work with mpremote) reboots the board
    # when the app has not called feed() for WATCHDOG_S seconds, e.g. when something blocks for good.
    def watch(self):
        self.feed()
        self.timer = machine.Timer(3)
        self.timer.init(period=2000, mode=machine.Timer.PERIODIC, callback=self._dog)

    def _dog(self, _):
        if time.ticks_diff(time.ticks_ms(), self.fed) > WATCHDOG_S * 1000:
            machine.reset()

    def feed(self):
        self.fed = time.ticks_ms()

    def unwatch(self):
        if self.timer:
            self.timer.deinit()
            self.timer = None

    # ---------- crash counter ----------
    def crashes(self):
        try:
            with open(CRASH) as f:
                d = json.load(f)
            return int(d.get('n', 0)), str(d.get('e', ''))
        except Exception:
            return 0, ''

    def set_crashes(self, n, e=''):
        try:
            with open(CRASH, 'w') as f:
                json.dump({'n': n, 'e': e[:80]}, f)
        except Exception:
            pass

    def healthy(self):
        if self.crashes()[0]:
            self.set_crashes(0)


hw = Hw()


async def boot_hold(a):
    # Forgot the hotspot password? Hold BOOT (GPIO0) for 5 s within the first 10 s after power-up: the password goes
    # back to the default and the first-setup page comes back. Polled, never an IRQ (an IRQ on GPIO0 crashed asyncio).
    try:
        p = machine.Pin(0, machine.Pin.IN, machine.Pin.PULL_UP)
    except Exception:
        return
    t0 = time.ticks_ms()
    down = None
    while True:
        now = time.ticks_ms()
        if p.value() == 0:
            if down is None:
                if time.ticks_diff(now, t0) > 10000:
                    return
                down = now
            elif time.ticks_diff(now, down) >= 5000:
                a.reset_password()
                return
        else:
            down = None
            if time.ticks_diff(now, t0) > 10000:
                return
        await asyncio.sleep_ms(100)


async def start(a):
    asyncio.create_task(boot_hold(a))
    await a.main()


def early_wifi():
    # v2: start the hotspot BEFORE the app's Python files are compiled. Compiling grows the Python heap into the memory
    # the Wi-Fi driver needs; started first, the driver gets its memory while it is still free ("WiFi Out of Memory"
    # was seen on the first boot of v2.0.0 otherwise). The app later calls hw.wifi() again, which is then a no-op.
    s = {'pw': 'servotester', 'wch': 6, 'hide': False}
    for f in ('/data/settings.json', '/data/settings.json.bak'):
        try:
            with open(f) as fh:
                d = json.load(fh)
            for k in s:
                if k in d:
                    s[k] = d[k]
            break
        except Exception:
            pass
    try:
        hw.wifi(s, '16 Channel Servo Tester')
    except Exception as e:
        print('early Wi-Fi start failed (the app retries):', repr(e))
        hw._wcfg = None
    gc.collect()


def run():
    gc.collect()
    try:
        gc.threshold(12 * 1024)            # collect early from the very start (see app.GC_EVERY)
    except Exception:
        pass
    n, err = hw.crashes()
    early_wifi()
    # Compile the app's modules one at a time and free the compiler's scratch memory after each one: compiling them
    # all in one go (import app) peaked high enough to starve the Wi-Fi / I2C / network drivers of their own memory.
    for mod in ('hub', 'limits', 'engine', 'store', 'pca9685', 'server', 'profiles', 'guard', 'led', 'chmsg', 'calib',
                'sec', 'app'):
        __import__(mod)
        gc.collect()
    import app
    a = app.App(hw, '/data', '/www', safe=n >= 3, crash=err)
    gc.collect()
    hw.watch()
    asyncio.run(start(a))

def go():
    try:
        run()
    except KeyboardInterrupt:
        hw.unwatch()
        print('stopped (Ctrl-C). Type "import main" to restart.')
    except Exception as e:
        hw.unwatch()
        sys.print_exception(e)
        n, _ = hw.crashes()
        hw.set_crashes(n + 1, repr(e))
        print('16 Channel Servo Tester crashed (%d in a row) - rebooting in 5 s' % (n + 1))
        time.sleep(5)
        machine.reset()
