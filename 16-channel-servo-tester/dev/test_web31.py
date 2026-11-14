"""v3.1 web resilience tests: compressed pages (.gz next to the page, sent only to browsers that accept gzip, the plain
file otherwise or when no .gz exists), one reused send buffer, and the live-stream pause when network memory is low."""
import os, sys, shutil, asyncio, gzip, json
HERE = os.path.dirname(os.path.abspath(__file__))
SRC = os.path.join(HERE, '..', 'src')
sys.path.insert(0, SRC)
sys.path.insert(0, HERE)
import app as appmod
from sim import SimHw
from util import ticks_ms, ticks_add

DATA = os.path.join(HERE, 'testdata_web31')
WWW = os.path.join(DATA, 'www')
PORT = 8137
fails = []


def check(name, cond, extra=''):
    print(('PASS ' if cond else 'FAIL ') + name + (' ' + str(extra) if not cond else ''))
    if not cond:
        fails.append(name)


async def get(path, gz):
    r, w = await asyncio.open_connection('127.0.0.1', PORT)
    w.write(('GET %s HTTP/1.1\r\nHost: 192.168.4.1\r\n%s\r\n' % (path, 'Accept-Encoding: gzip, deflate\r\n' if gz else '')).encode())
    await w.drain()
    raw = await r.read()
    w.close()
    head, _, body = raw.partition(b'\r\n\r\n')
    return head.decode(), body


async def main():
    shutil.rmtree(DATA, ignore_errors=True)
    shutil.copytree(os.path.join(SRC, 'www'), WWW, ignore=shutil.ignore_patterns('*.gz'))
    plain = open(os.path.join(WWW, 'index.html'), 'rb').read()
    with open(os.path.join(WWW, 'index.html.gz'), 'wb') as f:
        f.write(gzip.compress(plain, 9, mtime=0))
    a = appmod.App(SimHw(), os.path.join(DATA, 'd'), WWW, port=PORT, captive=False)
    await a.srv.start()

    h, b = await get('/', True)
    check('browser accepting gzip gets the .gz', 'Content-Encoding: gzip' in h and len(b) < len(plain) // 2, h)
    check('...and it unpacks to exactly the page', gzip.decompress(b) == plain)
    check('Content-Length is the compressed size', ('Content-Length: %d' % len(b)) in h)
    h, b = await get('/', False)
    check('browser without gzip gets the plain page', 'Content-Encoding' not in h and b == plain)
    h, b = await get('/cal', True)
    check('page without a .gz: plain file even if gzip is accepted', 'Content-Encoding' not in h and b'<html' in b)
    h1, b1 = await get('/', True)
    h2, b2 = await get('/', True)
    check('two page loads in a row identical (one reused send buffer)', b1 == b2)
    results = await asyncio.gather(*[get('/', True) for _ in range(3)])
    check('3 page loads at the same time all complete and correct', all(gzip.decompress(x[1]) == plain for x in results))

    class C:
        alive, live = True, None
        def __init__(self):
            self.ev = asyncio.Event()
            self.out = []
        def push(self, m):
            self.out.append(m)
    c = C()
    a.srv.clients.append(c)
    a.srv.calm = ticks_add(ticks_ms(), 3000)
    a.srv.broadcast(b'{"t":"live"}', live=True)
    check('network memory low: live stream paused', c.live is None)
    a.srv.broadcast({'t': 'toast', 'm': 'x'})
    check('...but normal messages (E-STOP news, toasts) still go out', len(c.out) == 1)
    a.srv.calm = ticks_add(ticks_ms(), -1)
    a.srv.broadcast(b'{"t":"live"}', live=True)
    check('after the pause the live stream resumes', c.live == b'{"t":"live"}' and a.srv.calm is None)

    a.srv.srv.close()
    shutil.rmtree(DATA, ignore_errors=True)
    print('\n%d failure(s)' % len(fails))
    sys.exit(1 if fails else 0)


asyncio.run(main())
