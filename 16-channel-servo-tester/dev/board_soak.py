# Runs ON the ESP32 (mpremote connect COMx run dev/board_soak.py): a memory soak test under real load.
# The real app is started with its real web server; then 3 "phones" connect to it over the board's own network stack
# (WebSocket to 127.0.0.1:80) and keep it busy: sliders (set), limit changes (lim, saved to flash), full-state reloads
# (hello), system requests, plus page downloads over HTTP. Every 0.5 s the free memory of BOTH heaps is recorded:
#   Python heap (gc)  and  the ESP-IDF heap (Wi-Fi, sockets, I2C live there).
# Your saved data is copied aside first and put back at the end; the board then restarts normally.
import gc, os, sys, time, esp32, machine
gc.collect()
SECS = 180
try:
    SECS = int(open('/soak_secs.txt').read())      # optional: a shorter test
    os.remove('/soak_secs.txt')
except (OSError, ValueError):
    pass
for a in sys.argv[1:] if hasattr(sys, 'argv') else []:
    if a.isdigit():
        SECS = int(a)

# --- keep the team's data safe ---
BK = '/soakbak'
try:
    os.mkdir(BK)
except OSError:
    pass


def cp(a, b):
    with open(a, 'rb') as f, open(b, 'wb') as g:
        while True:
            x = f.read(512)
            if not x:
                break
            g.write(x)


saved = [n for n in os.listdir('/data') if n.endswith('.json')]
for n in saved:
    cp('/data/' + n, BK + '/' + n)

# --- the real hardware glue from start.py, without starting the app the normal way (start.go()) ---
if '/rom' in sys.path:
    sys.path.remove('/rom')
sys.path.insert(0, '/rom')
import start
hw = start.hw
hw.locked = False                      # skip the first-setup lock for the test only (nothing is saved about it)
start.early_wifi()
import asyncio, json
import app as appmod
gc.collect()
A = appmod.App(hw, '/data', '/www')
gc.collect()

st = {'live_min': 1 << 30, 'gc_min': 1 << 30, 'idf_min': 1 << 30, 'blk_min': 1 << 30, 'rx': [0, 0, 0], 'tx': 0, 'err': [], 'pages': 0,
      'gc_start': gc.mem_free()}


def idf():
    h = esp32.idf_heap_info(esp32.HEAP_DATA)
    return sum(x[1] for x in h), max(x[2] for x in h)


async def monitor():
    n = 0
    while True:
        n += 1
        if n % 4 == 0:                      # every 2 s: what is really in use (garbage collected first)
            gc.collect()
            st['live_min'] = min(st['live_min'], gc.mem_free())
        f = gc.mem_free()
        t, b = idf()
        st['gc_min'] = min(st['gc_min'], f)
        st['idf_min'] = min(st['idf_min'], t)
        st['blk_min'] = min(st['blk_min'], b)
        await asyncio.sleep_ms(500)


def frame(obj):
    p = json.dumps(obj).encode()
    n = len(p)
    hd = bytes([0x81, 0x80 | n]) if n < 126 else bytes([0x81, 0xFE, n >> 8, n & 255])
    return hd + b'\x00\x00\x00\x00' + p        # mask key 0 = payload unchanged


async def phone(k):
    r, w = await asyncio.open_connection('127.0.0.1', 80)
    w.write(b'GET /ws HTTP/1.1\r\nHost: x\r\nUpgrade: websocket\r\nConnection: Upgrade\r\n'
            b'Sec-WebSocket-Key: dGhlIHNhbXBsZSBub25jZQ==\r\nSec-WebSocket-Version: 13\r\n\r\n')
    await w.drain()

    async def rx():
        while True:
            d = await r.read(256)
            if not d:
                return
            st['rx'][k] += len(d)
    asyncio.create_task(rx())

    async def tx(o):
        w.write(frame(o))
        await w.drain()
        st['tx'] += 1
    await tx({'t': 'hello'})
    if k == 0:
        await tx({'t': 'master', 'on': True})
        await tx({'t': 'en', 'ids': list(range(14)), 'on': True})
    n = 0
    while True:
        n += 1
        await tx({'t': 'set', 'i': (n + 5 * k) % 14, 'v': 1000 + (n * 37 + k * 101) % 1000})
        if n % 40 == 0:
            await tx({'t': 'hello'})                     # full state again: the biggest burst of messages
        if n % 25 == 0:
            await tx({'t': 'sys'})
        if k == 1 and n % 80 == 0:
            await tx({'t': 'lim', 'i': 15, 'd': {'mx': 1900 if (n // 80) % 2 else 2000}, 'q': n})
        await asyncio.sleep_ms(120)


async def browser():
    while True:
        await asyncio.sleep(15)
        w = None
        try:
            r, w = await asyncio.open_connection('127.0.0.1', 80)
            w.write(b'GET / HTTP/1.1\r\nHost: x\r\n\r\n')
            await w.drain()
            got = 0
            while True:
                d = await r.read(512)
                if not d:
                    break
                got += len(d)
            st['pages'] += 1 if got > 20000 else 0
        except Exception as e:
            st['err'].append('page ' + repr(e))
        if w:
            try:
                w.close()
                await w.wait_closed()
            except Exception:
                pass


async def run():
    tl = [('built', gc.mem_alloc() + gc.mem_free(), idf()[0])]
    asyncio.create_task(A.main())
    for k in range(8):
        await asyncio.sleep_ms(500)
        tl.append(('%.1fs' % ((k + 1) / 2), gc.mem_alloc() + gc.mem_free(), idf()[0]))
    st['tl'] = tl
    print('start-up timeline (stage, python heap TOTAL, network free):', tl)
    st['gc_up'] = gc.mem_free()
    st['idf_up'] = idf()
    asyncio.create_task(monitor())
    for k in range(3):
        try:
            asyncio.create_task(phone(k))
        except Exception as e:
            st['err'].append('phone %d %r' % (k, e))
        await asyncio.sleep_ms(300)
    asyncio.create_task(browser())
    t0 = time.ticks_ms()
    while time.ticks_diff(time.ticks_ms(), t0) < SECS * 1000:
        await asyncio.sleep(5)


try:
    asyncio.run(asyncio.wait_for(run(), SECS + 30))
except Exception as e:
    if not isinstance(e, asyncio.TimeoutError):
        st['err'].append('run ' + repr(e))
gc.collect()
print('SOAK %d s, 3 phones + page loads every 15 s' % SECS)
print('python heap free: start %d, app up %d, lowest IN USE after cleanup %d free, lowest momentary %d, end %d' %
      (st['gc_start'], st['gc_up'], st['live_min'], st['gc_min'], gc.mem_free()))
print('idf heap free (Wi-Fi/sockets): app up %d (largest block %d), LOWEST %d, lowest largest block %d' %
      (st['idf_up'][0], st['idf_up'][1], st['idf_min'], st['blk_min']))
print('app guard lowest: python %d, network %d; phones now: %d' % (A.min_mem, A.min_idf, len(A.srv.clients)))
print('sent %d commands, received bytes per phone %s, full pages %d' % (st['tx'], st['rx'], st['pages']))
print('errors:', st['err'][:5])
print('start-up timeline (stage, python heap TOTAL, network free):', st.get('tl'))
print('app log (memory / drops / crashes):', [x for x in A.logs if any(s in str(x) for s in ('mem', 'drop', 'crash', 'slow', 'MemoryError', 'cut'))][-8:])
for n in saved:
    cp(BK + '/' + n, '/data/' + n)
    os.remove(BK + '/' + n)
os.rmdir(BK)
print('data restored; the board restarts in 2 s')
# restart a moment AFTER this script has returned, so mpremote finishes cleanly instead of hanging on the reset
machine.Timer(0).init(mode=machine.Timer.ONE_SHOT, period=2000, callback=lambda t: machine.reset())
