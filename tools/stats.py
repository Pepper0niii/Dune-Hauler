"""Project statistics for the docs: counts the code, the test checks and the page sizes, and draws the charts in
docs/img/stats-*.svg plus docs/STATS.md. PC only (nothing here goes to the board), standard library only.

    python tools/stats.py

Measured numbers (memory, Wi-Fi tests) are in MEASURED below, with where they come from - update them after a new
measurement on the real board."""
import os, re, gzip, json, subprocess, datetime

ROOT = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'))
APP = os.path.join(ROOT, '16-channel-servo-tester')
IMG = os.path.join(ROOT, 'docs', 'img')

# ---- measured on the real board (ESP32-WROOM-32, CH340), see CHANGELOG 3.1.0 / docs/DEVELOPER.md ----
MEASURED = {
    # free memory (KB) after start-up, firmware ESP32_SERVO_TESTER_PAD (MicroPython 1.29 + ROMFS + Bluepad32)
    'idf_free': [('Boot, no app', 99), ('+ Wi-Fi hotspot', 62), ('+ Bluetooth', 32)],
    # Wi-Fi load test, 2 simulated phones (page loads, 10 slider moves/s, pings), backup/run_probe.ps1
    'wifi': [  # (label, pings ok, pings sent, WebSocket drops, pages ok, pages tried)
        ('3.0 pairing search on', 2, 47, None, 1, 5),
        ('3.1 before WPA2 fix', 145, 160, 8, 12, 13),
        ('3.1 final (240 s)', 233, 233, 0, 20, 20),
    ],
}

# what each module does (one line, for the code map)
ROLE = {
    'main.py': 'boot: imports start', 'start.py': 'hardware, Wi-Fi hotspot, watchdog, safe mode',
    'app.py': 'the App: state, messages, boot profile, backup', 'engine.py': 'channels, limits clipping, Reverse, motion',
    'limits.py': 'the ONE place limits change (checked as a set)', 'calib.py': 'guided calibration, Set HOME, unlock',
    'chmsg.py': 'channel / scene / sequence / preset messages', 'profiles.py': 'profiles: save, load, boot, undo',
    'pad.py': 'PS4 controller: sticks, buttons, rumble, light', 'padmap.py': 'pad: which button does what, the four couplers',
    'rec.py': 'pad: record and play the arm moves', 'server.py': 'async HTTP + WebSocket server, captive portal',
    'sec.py': 'password, first setup, rate limit, phone limit', 'guard.py': 'memory guard, [mem] log, failsafe, idle',
    'hub.py': 'event hub: change -> small messages', 'store.py': 'safe flash storage (temp, read back, swap, .bak)',
    'pca9685.py': 'PCA9685 driver (I2C)', 'led.py': 'status LED patterns', 'util.py': 'MicroPython / PC shims',
    'index.html': 'the app (5 tabs)', 'cal.html': 'calibration page', 'pad.html': 'PS4 controller page',
    'setup.html': 'first setup: own password', 'addons/clamp/page.html': 'Project Clamp v19 page',
}


def count(p):
    n = 0
    for _ in open(p, encoding='utf-8', errors='replace'):
        n += 1
    return n


def code():
    py, www = [], []
    src = os.path.join(APP, 'src')
    for f in sorted(os.listdir(src)):
        if f.endswith('.py'):
            py.append((f, count(os.path.join(src, f)), os.path.getsize(os.path.join(src, f))))
    for base, _, files in os.walk(os.path.join(src, 'www')):
        for f in sorted(files):
            if f.endswith('.html'):
                p = os.path.join(base, f)
                raw = open(p, 'rb').read()
                rel = os.path.relpath(p, os.path.join(src, 'www')).replace('\\', '/')
                www.append((rel, count(p), len(raw), len(gzip.compress(raw, 9, mtime=0))))
    return py, www


def checks():
    out = []
    dev = os.path.join(APP, 'dev')
    for f in sorted(os.listdir(dev)):
        if (f.startswith('test_') or f == 'selftest.py') and f.endswith('.py'):
            name = f[5:-3] if f.startswith('test_') else 'selftest'
            out.append((name, len(re.findall(r'\bcheck\(', open(os.path.join(dev, f), encoding='utf-8').read()))))
    return out


def history():
    # (version, date, checks) at the last commit of each version, from git
    def git(*a):
        return subprocess.run(['git', '-C', ROOT] + list(a), capture_output=True, text=True, encoding='utf-8',
                              errors='replace').stdout
    seen = {}
    for line in git('log', '--reverse', '--date=short', '--pretty=%h %ad').split('\n'):
        if not line.strip():
            continue
        h, d = line.split()
        m = re.search(r"VERSION = '([\d.]+)'", git('show', h + ':16-channel-servo-tester/src/app.py'))
        if not m:
            continue
        files = [f for f in git('ls-tree', '--name-only', h, '16-channel-servo-tester/dev/').split('\n')
                 if os.path.basename(f).startswith(('test_', 'selftest')) and f.endswith('.py')]
        seen[m.group(1)] = (d, sum(len(re.findall(r'\bcheck\(', git('show', h + ':' + f))) for f in files))
    known = set(v for v, _, _ in versions())          # (an in-between commit with a version that never shipped is not a release)
    return [(v, d, n) for v, (d, n) in seen.items() if v in known]


def versions():
    cl = open(os.path.join(ROOT, 'CHANGELOG.md'), encoding='utf-8').read()
    return re.findall(r'^## (\d+\.\d+\.\d+)(?: \(([\d-]+)\))? - (.*)$', cl, re.M)


# ---- tiny SVG charts (white card, readable on GitHub light and dark) ----
FONT = 'font-family="Segoe UI,Helvetica,Arial,sans-serif"'
C1, C2, C3, GREY = '#2f81f7', '#2ea043', '#d29922', '#8c959f'


def esc(s):
    return str(s).replace('&', '&amp;').replace('<', '&lt;')


def hbars(name, title, rows, unit='', color=C1, w=760, label_w=230):
    # rows: (label, value, note)
    bar_h, gap, top = 22, 8, 54
    h = top + len(rows) * (bar_h + gap) + 30
    mx = max(r[1] for r in rows) or 1
    span = w - label_w - 150
    o = ['<svg xmlns="http://www.w3.org/2000/svg" width="%d" height="%d" viewBox="0 0 %d %d">' % (w, h, w, h),
         '<rect width="100%" height="100%" rx="10" fill="#ffffff" stroke="#d0d7de"/>',
         '<text x="20" y="32" %s font-size="17" font-weight="700" fill="#1f2328">%s</text>' % (FONT, esc(title))]
    for k, (lab, v, note) in enumerate(rows):
        y = top + k * (bar_h + gap)
        bw = max(2, span * v / mx)
        o.append('<text x="%d" y="%d" %s font-size="13" fill="#1f2328" text-anchor="end">%s</text>' % (label_w - 10, y + 16, FONT, esc(lab)))
        o.append('<rect x="%d" y="%d" width="%.1f" height="%d" rx="4" fill="%s"/>' % (label_w, y, bw, bar_h, color))
        o.append('<text x="%.1f" y="%d" %s font-size="13" fill="#1f2328">%s%s%s</text>' % (
            label_w + bw + 8, y + 16, FONT, esc(v), unit, ('  ' + esc(note)) if note else ''))
    o.append('</svg>')
    open(os.path.join(IMG, name), 'w', encoding='utf-8').write('\n'.join(o))


def pair_bars(name, title, rows, la, lb, unit, w=760, label_w=200):
    # rows: (label, a, b) drawn as two thin bars
    top, bh, gap = 70, 12, 14
    h = top + len(rows) * (2 * bh + gap) + 24
    mx = max(max(r[1], r[2]) for r in rows) or 1
    span = w - label_w - 120
    o = ['<svg xmlns="http://www.w3.org/2000/svg" width="%d" height="%d" viewBox="0 0 %d %d">' % (w, h, w, h),
         '<rect width="100%" height="100%" rx="10" fill="#ffffff" stroke="#d0d7de"/>',
         '<text x="20" y="32" %s font-size="17" font-weight="700" fill="#1f2328">%s</text>' % (FONT, esc(title)),
         '<rect x="20" y="44" width="12" height="12" fill="%s"/><text x="38" y="55" %s font-size="12" fill="#1f2328">%s</text>' % (GREY, FONT, esc(la)),
         '<rect x="200" y="44" width="12" height="12" fill="%s"/><text x="218" y="55" %s font-size="12" fill="#1f2328">%s</text>' % (C2, FONT, esc(lb))]
    for k, (lab, a, b) in enumerate(rows):
        y = top + k * (2 * bh + gap)
        o.append('<text x="%d" y="%d" %s font-size="13" fill="#1f2328" text-anchor="end">%s</text>' % (label_w - 10, y + 17, FONT, esc(lab)))
        for j, (v, col) in enumerate(((a, GREY), (b, C2))):
            bw = max(2, span * v / mx)
            yy = y + j * bh
            o.append('<rect x="%d" y="%d" width="%.1f" height="%d" rx="3" fill="%s"/>' % (label_w, yy, bw, bh - 2, col))
            o.append('<text x="%.1f" y="%d" %s font-size="11" fill="#1f2328">%.1f%s</text>' % (label_w + bw + 6, yy + 10, FONT, v, unit))
    o.append('</svg>')
    open(os.path.join(IMG, name), 'w', encoding='utf-8').write('\n'.join(o))


def main():
    py, www = code()
    ck = checks()
    vs = versions()
    log = subprocess.run(['git', '-C', ROOT, 'log', '--date=short', '--pretty=%ad'], capture_output=True, text=True).stdout.split()
    py_lines, www_lines = sum(r[1] for r in py), sum(r[1] for r in www)
    total_checks = sum(c for _, c in ck)

    hbars('stats-code.svg', 'Code on the board - lines per file (%d Python + %d page lines)' % (py_lines, www_lines),
          [(f, n, ROLE.get(f, '')[:46]) for f, n, _ in sorted(py, key=lambda r: -r[1])] +
          [(f, n, ROLE.get(f, '')[:46]) for f, n, _, _ in sorted(www, key=lambda r: -r[1])], '', C1, 980, 200)
    hist = history()
    hbars('stats-history.svg', 'Automated checks at each release (counted in git history)',
          [(v + '  ' + d[5:], n, '') for v, d, n in hist], '', '#8250df')
    hbars('stats-tests.svg', 'Automated checks per test suite - %d in total (tools\\test.ps1)' % total_checks,
          sorted([(n, c, '') for n, c in ck], key=lambda r: -r[1]), '', C2)
    pair_bars('stats-pages.svg', 'Web pages: size on the board (KB) - plain vs sent gzip-compressed (v3.1)',
              [(f, a / 1024, b / 1024) for f, _, a, b in www], 'plain', 'gzip (what the phone downloads)', ' KB')
    hbars('stats-memory.svg', 'Network memory free on the board (KB, measured 2026-11-15)',
          [(l, v, '') for l, v in MEASURED['idf_free']], ' KB', C3)
    pair_bars('stats-wifi.svg', 'Wi-Fi load test, 2 phones: % that got through (measured on the board)',
              [(l, 100.0 * po / ps, 100.0 * pg / pt) for l, po, ps, _, pg, pt in MEASURED['wifi']],
              'pings', 'page loads', ' %')

    md = ['# Project statistics', '',
          '_Generated by `python tools/stats.py` on %s from the code in this branch. Memory and Wi-Fi numbers were measured '
          'on the real board (see the [changelog](../CHANGELOG.md))._' % datetime.date.today().isoformat(), '',
          '| | |', '|---|---|',
          '| Version | **%s** (%s) |' % (vs[0][0], vs[0][1]),
          '| Releases | %d (%s ... %s) |' % (len(vs), vs[-1][0], vs[0][0]),
          '| Commits on this branch | %d, from %s to %s |' % (len(log), log[-1] if log else '-', log[0] if log else '-'),
          '| Python on the board | %d files, %d lines |' % (len(py), py_lines),
          '| Web pages | %d pages, %d lines, %.0f KB plain / %.0f KB gzip |' % (
              len(www), www_lines, sum(r[2] for r in www) / 1024, sum(r[3] for r in www) / 1024),
          '| Automated checks | **%d** in %d suites, plus `dev/board_check.py` on the real board |' % (total_checks, len(ck)),
          '', '![Code per file](img/stats-code.svg)', '', '![Checks per suite](img/stats-tests.svg)', '',
          '![Checks per release](img/stats-history.svg)', '', '![Page sizes](img/stats-pages.svg)', '', '![Memory](img/stats-memory.svg)', '',
          '![Wi-Fi test](img/stats-wifi.svg)', '',
          '## Wi-Fi load test in numbers', '',
          '| Run | Pings | WebSocket drops | Page loads |', '|---|---|---|---|']
    for l, po, ps, dr, pg, pt in MEASURED['wifi']:
        md.append('| %s | %d / %d | %s | %d / %d |' % (l, po, ps, '-' if dr is None else dr, pg, pt))
    md += ['', '## Code map', '', '| File | Lines | What it does |', '|---|---|---|']
    for f, n, _ in py:
        md.append('| `src/%s` | %d | %s |' % (f, n, ROLE.get(f, '')))
    for f, n, a, b in www:
        md.append('| `src/www/%s` | %d | %s (%.1f KB, %.1f KB gzip) |' % (f, n, ROLE.get(f, ''), a / 1024, b / 1024))
    open(os.path.join(ROOT, 'docs', 'STATS.md'), 'w', encoding='utf-8').write('\n'.join(md) + '\n')
    print(json.dumps({'version': vs[0][0], 'py_lines': py_lines, 'www_lines': www_lines, 'checks': total_checks,
                      'suites': len(ck), 'commits': len(log), 'files': len(py), 'pages': len(www)}))


if __name__ == '__main__':
    main()
