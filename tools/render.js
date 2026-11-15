// Render STL scenes to PNG with headless Chromium + three.js.
// usage: node tools/render.js <scene.json> <views.json> <outdir> [width] [height] [scale]
// needs: npm install (in tools/) and Playwright with Chromium
const http = require('http'), fs = require('fs'), path = require('path');
const { chromium } = require('playwright');

const [scenePath, viewsPath, outDir, w = '1500', h = '1000', scale = '1'] = process.argv.slice(2);
const MIME = { '.html': 'text/html', '.js': 'text/javascript', '.json': 'application/json', '.stl': 'model/stl' };

const server = http.createServer((req, res) => {
  const p = decodeURIComponent(req.url.split('?')[0]);
  fs.readFile(p, (err, data) => {
    if (err) { res.writeHead(404); res.end('nf'); return; }
    res.writeHead(200, { 'Content-Type': MIME[path.extname(p)] || 'application/octet-stream' });
    res.end(data);
  });
});

(async () => {
  await new Promise(r => server.listen(0, '127.0.0.1', r));
  const port = server.address().port;
  const browser = await chromium.launch({ args: ['--use-angle=swiftshader', '--enable-unsafe-swiftshader', '--ignore-gpu-blocklist'] });
  const page = await browser.newPage({ viewport: { width: +w, height: +h }, deviceScaleFactor: +scale });
  page.on('pageerror', e => console.log('pageerror:', e.message));
  await page.goto(`http://127.0.0.1:${port}${path.join(__dirname, 'render.html')}?scene=${encodeURIComponent(path.resolve(scenePath))}`);
  await page.waitForFunction('window.ready === true || window.loadError', null, { timeout: 180000 });
  const err = await page.evaluate('window.loadError');
  if (err) { console.log('LOAD ERROR', err); process.exit(1); }
  const views = JSON.parse(fs.readFileSync(viewsPath, 'utf8'));
  fs.mkdirSync(outDir, { recursive: true });
  for (const v of views) {
    await page.evaluate(v => window.setView(v), v);
    await page.waitForTimeout(50);
    const out = path.join(outDir, v.name + '.png');
    await page.screenshot({ path: out });
    console.log('wrote', out);
  }
  await browser.close(); server.close();
})().catch(e => { console.error(e); process.exit(1); });
