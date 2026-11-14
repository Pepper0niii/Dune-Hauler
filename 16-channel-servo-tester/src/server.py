# Tiny async HTTP + WebSocket server and captive-portal DNS responder.
import json, os, hashlib, binascii, gc
from util import asyncio, sleep_ms, MP, ticks_ms, ticks_diff

GUID = '258EAFA5-E914-47DA-95CA-C5AB0DC85B11'
PORTAL = 'http://192.168.4.1/'
MAX_BODY = 48 * 1024
MAX_WS = 6 * 1024
CAPTIVE = ('/generate_204', '/gen_204', '/hotspot-detect.html', '/library/test/success.html',
           '/connecttest.txt', '/ncsi.txt', '/redirect', '/canonical.html', '/success.txt', '/check_network_status.txt')


def head(op, n):
    if n < 126:
        return bytes((0x80 | op, n))
    if n < 65536:
        return bytes((0x80 | op, 126)) + n.to_bytes(2, 'big')
    return bytes((0x80 | op, 127)) + n.to_bytes(8, 'big')


def frame(op, payload):
    return head(op, len(payload)) + payload


async def read_frame(r):
    h = await r.readexactly(2)
    op = h[0] & 0x0F
    ln = h[1] & 0x7F
    masked = h[1] & 0x80
    if ln == 126:
        ln = int.from_bytes(await r.readexactly(2), 'big')
    elif ln == 127:
        ln = int.from_bytes(await r.readexactly(8), 'big')
    if ln > MAX_WS:
        raise ValueError('ws frame too large')
    mask = await r.readexactly(4) if masked else None
    data = await r.readexactly(ln) if ln else b''
    if mask:
        data = bytes(b ^ mask[i & 3] for i, b in enumerate(data))
    return op, data


MAX_CLIENTS = 3         # phones connected at the same time (v2: a 4th is refused, see Server.ws)
IDLE_MS = 20000         # a phone silent this long (pages ping every 8 s) is considered gone when the room is full
MAX_QUEUE = 60          # a phone that falls this far behind is dropped (it reconnects and gets a fresh full state)
MAX_QBYTES = 8192       # v2: ... or that has this many bytes waiting (60 big messages could fill the whole heap)


class Client:
    def __init__(self, w):
        self.w = w
        self.out = []
        self.qb = 0                     # bytes waiting in self.out
        self.live = None
        self.alive = True
        self.fails = 0
        self.seen = ticks_ms()          # last time this phone sent anything
        self.ev = asyncio.Event()       # set whenever there is something to send: the task sleeps otherwise

    def push(self, m):
        if len(self.out) >= MAX_QUEUE or self.qb + len(m) > MAX_QBYTES:
            self.alive = False
            self.out = []               # free the backlog at once
            self.qb = 0
        else:
            self.out.append(m)
            self.qb += len(m)
        self.ev.set()

    def later(self, fn):
        # queue a message that is only built (fn() -> dict -> JSON) when it is its turn to be sent
        if len(self.out) >= MAX_QUEUE:
            self.alive = False
        else:
            self.out.append(fn)
        self.ev.set()

    def send(self, obj):
        if not isinstance(obj, bytes):
            try:
                obj = json.dumps(obj).encode()
            except MemoryError:
                gc.collect()
                obj = json.dumps(obj).encode()
        self.push(obj)

    async def run(self):
        while self.alive:
            try:
                if self.out:
                    m = self.out.pop(0)
                    if callable(m):
                        m = json.dumps(m()).encode()
                    else:
                        self.qb -= len(m)
                elif self.live is not None:
                    m, self.live = self.live, None
                else:
                    self.ev.clear()
                    await self.ev.wait()
                    continue
                self.w.write(head(1, len(m)))  # header and payload written separately: no copy of the message
                self.w.write(m)
                await self.w.drain()
                await sleep_ms(0)
            except MemoryError:                 # heap too full right now: free what we can and try this frame again
                gc.collect()
                self.fails += 1
                if self.fails > 30:
                    self.alive = False
                else:
                    self.out.insert(0, m)
                    if not callable(m):
                        self.qb += len(m)
                    await sleep_ms(100)
            except Exception:
                self.alive = False
        try:
            self.w.close()          # a dropped (too slow / broken) phone: free its socket so the reader task ends too
        except Exception:
            pass


class Server:
    def __init__(self, app, port=80):
        self.app = app
        self.port = port
        self.clients = []
        self.max_cl = MAX_CLIENTS       # v3: 2 while Bluetooth (PS4 controller) is running - it needs the RAM
        self.fbuf = bytearray(1024)
        self.calm = None                # v3.1: until this time no live stream (network memory low, guard.py)
        self.srv = None

    async def start(self):
        self.srv = await asyncio.start_server(self.handle, '0.0.0.0', self.port)

    def broadcast(self, obj, live=False, skip=None):
        if live and self.calm is not None:
            if ticks_diff(self.calm, ticks_ms()) > 0:
                return
            self.calm = None
        m = obj if isinstance(obj, bytes) else json.dumps(obj).encode()
        for c in self.clients:
            if c is skip or not c.alive:
                continue
            if live:
                c.live = m
                c.ev.set()
            else:
                c.push(m)

    # ---- HTTP ----
    async def reply(self, w, code, ctype, body=b'', extra=''):
        if isinstance(body, str):
            body = body.encode()
        w.write(('HTTP/1.1 %s\r\nContent-Type: %s\r\nContent-Length: %d\r\nConnection: close\r\n%s\r\n'
                 % (code, ctype, len(body), extra)).encode())
        if body:
            w.write(body)
        await w.drain()

    async def handle(self, r, w):
        try:
            line = await r.readline()
            if not line:
                return
            parts = line.decode().split()
            if len(parts) < 2:
                return
            method, path = parts[0], parts[1]
            if MP:
                print('[http]', method, path)       # visible on the serial console: shows what the phones ask for
            hdr = {}
            while True:
                l = await r.readline()
                if l in (b'\r\n', b'\n', b''):
                    break
                k, _, v = l.decode().partition(':')
                hdr[k.strip().lower()] = v.strip()
            if 'websocket' in hdr.get('upgrade', '').lower() and path.startswith('/ws'):
                await self.ws(r, w, hdr)
                return
            body = b''
            n = int(hdr.get('content-length', '0') or 0)
            if n > MAX_BODY:
                await self.reply(w, '413 Payload Too Large', 'text/plain', 'too large')
                return
            if n:
                body = await r.readexactly(n)
            await self.route(method, path, hdr, body, w)
        except Exception as e:
            if MP:
                import sys
                sys.print_exception(e)          # never silent: a request that fails on the board must show why
            else:
                print('http error:', repr(e))
        finally:
            try:
                w.close()
                await w.wait_closed()
            except Exception:
                pass

    async def route(self, method, path, hdr, body, w):
        q = ''
        if '?' in path:
            path, q = path.split('?', 1)
        pg = self.app.page_for(path) if method == 'GET' else None     # v2 pages: /cal, first-setup lock (sec.py)
        gz = 'gzip' in hdr.get('accept-encoding', '')
        if pg:
            await self.file(w, self.app.www + '/' + pg, 'text/html; charset=utf-8', gz)
        elif path in ('/', '/index.html') and method == 'GET':
            await self.file(w, self.app.www + '/index.html', 'text/html; charset=utf-8', gz)
        elif path.startswith('/api/') and path != '/api/ping' and self.app.locked():
            await self.reply(w, '403 Forbidden', 'text/plain', 'Set a new Wi-Fi password first (open http://192.168.4.1/)')
        elif path == '/api/export' and method == 'GET':
            w.write(b'HTTP/1.1 200 OK\r\nContent-Type: application/json\r\nConnection: close\r\n'
                    b'Content-Disposition: attachment; filename="16-channel-servo-tester-backup.json"\r\n\r\n')
            await self.app.export(w)
        elif path == '/api/import' and method == 'POST':
            part = q.split('part=')[-1] if 'part=' in q else ''
            ok, msg = self.app.import_part(part, body)
            await self.reply(w, '200 OK', 'application/json', json.dumps({'ok': ok, 'msg': msg}))
        elif path == '/api/ping':
            await self.reply(w, '200 OK', 'text/plain', 'ok')
        elif path.startswith('/a/') and method == 'GET':        # add-on pages: /a/<id>
            aid = self.app.safe_id(path[3:].strip('/'))
            a = self.app.addons.get(aid)
            if a and a['page']:
                await self.file(w, self.app.addon_dir(aid) + '/page.html', 'text/html; charset=utf-8', gz)
            else:
                await self.reply(w, '404 Not Found', 'text/plain', 'add-on not installed (deleted?)')
        elif path in CAPTIVE or hdr.get('host', '').split(':')[0] not in ('192.168.4.1', 'localhost', '127.0.0.1', ''):
            await self.reply(w, '302 Found', 'text/plain', '', 'Location: %s\r\n' % PORTAL)
        else:
            await self.reply(w, '404 Not Found', 'text/plain', 'not found')

    async def file(self, w, path, ctype, gz=False):
        # v3.1: pages are stored gzip-compressed too (deploy.ps1 makes <page>.gz): the 89 KB app goes over the air as
        # ~20 KB, so a page load holds the radio and the network memory for a quarter of the time.
        enc = ''
        try:
            if gz:
                try:
                    os.stat(path + '.gz')
                    path, enc = path + '.gz', 'Content-Encoding: gzip\r\n'
                except OSError:
                    pass
            size = os.stat(path)[6]
            f = open(path, 'rb')
        except OSError:
            await self.reply(w, '404 Not Found', 'text/plain', 'missing ' + path)
            return
        w.write(('HTTP/1.1 200 OK\r\nContent-Type: %s\r\nContent-Length: %d\r\nCache-Control: no-cache\r\n%s'
                 'Connection: close\r\n\r\n' % (ctype, size, enc)).encode())
        buf = self.fbuf                                    # one buffer for every page load (no 1 KB garbage per chunk)
        try:
            while True:
                n = f.readinto(buf)
                if not n:
                    break
                w.write(buf if n == len(buf) else buf[:n])
                await w.drain()
            if MP:
                print('[http] sent', path)
        finally:
            f.close()

    # ---- WebSocket ----
    async def ws(self, r, w, hdr):
        self.clients = [c for c in self.clients if c.alive]
        if len(self.clients) >= self.max_cl:        # room full: forget phones that went silent (walked away, slept)
            now = ticks_ms()
            for c in self.clients:
                if ticks_diff(now, c.seen) > IDLE_MS:
                    c.alive = False
                    c.ev.set()                      # its sender task wakes, sees alive=False and closes the socket
            self.clients = [c for c in self.clients if c.alive]
        if len(self.clients) >= self.max_cl:
            await self.reply(w, '503 Service Unavailable', 'text/plain',
                             'Too many phones connected (max %d). Close the app on another phone and try again.' % self.max_cl)
            return
        key = hdr.get('sec-websocket-key', '')
        acc = binascii.b2a_base64(hashlib.sha1((key + GUID).encode()).digest()).strip().decode()
        w.write(('HTTP/1.1 101 Switching Protocols\r\nUpgrade: websocket\r\nConnection: Upgrade\r\n'
                 'Sec-WebSocket-Accept: %s\r\n\r\n' % acc).encode())
        await w.drain()
        cl = Client(w)
        self.clients.append(cl)
        task = asyncio.create_task(cl.run())
        self.app.client_joined()
        try:
            await self.app.hello(cl)
            while cl.alive:
                op, data = await read_frame(r)
                cl.seen = ticks_ms()
                if op == 8:
                    break
                if op == 9:
                    continue
                if op == 1:
                    try:
                        msg = json.loads(data)
                    except ValueError:
                        continue
                    if not self.app.screen(cl, msg):    # sec.py: shape, numbers, password rules
                        continue
                    await self.app.on_msg(cl, msg)
        except Exception as e:
            if MP:
                import sys
                sys.print_exception(e)          # a failing handshake / hello must never be silent on the board
            else:
                print('ws closed:', repr(e))
        finally:
            cl.alive = False
            if cl in self.clients:
                self.clients.remove(cl)
            task.cancel()
            self.app.client_left()


# ---- captive portal DNS: answers every A query with our own IP ----
async def dns_server(ip='192.168.4.1'):
    import socket
    s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    s.setblocking(False)
    s.bind(('0.0.0.0', 53))
    ipb = bytes(int(x) for x in ip.split('.'))
    busy = 0                # after a query, poll fast for a while (a phone sends several); otherwise sleep longer
    while True:
        try:
            data, addr = s.recvfrom(256)
            busy = 50
        except OSError:
            await sleep_ms(30 if busy else 250)
            busy = max(0, busy - 1)
            continue
        try:
            i = 12
            while data[i] != 0:
                i += data[i] + 1
            q = data[12:i + 5]
            resp = (data[:2] + b'\x81\x80' + data[4:6] + data[4:6] + b'\x00\x00\x00\x00' + q +
                    b'\xc0\x0c\x00\x01\x00\x01\x00\x00\x00\x3c\x00\x04' + ipb)
            s.sendto(resp, addr)
        except Exception:
            pass
        await sleep_ms(0)
