// Thumbnails for the object editor's catalogue: node scripts/library_icons.mjs [name ...]
// Renders assets/library/<name>.glb (every asset of index.json without an icon, or the names given) to
// assets/library/icons/<name>.png, 128 px on transparent. The road signs get theirs from road_signs.py (their face).
import { createServer } from 'http';
import { readFileSync, existsSync, writeFileSync, mkdirSync } from 'fs';
import { extname, join, normalize } from 'path';
import { launch } from './browser.mjs';

const root = new URL('..', import.meta.url).pathname;
const lib = join(root, 'assets/library');
const types = { '.html': 'text/html', '.js': 'text/javascript', '.glb': 'model/gltf-binary', '.png': 'image/png' };
const server = createServer((req, res) => {
  const path = normalize(join(root, decodeURIComponent(new URL(req.url, 'http://x').pathname)));
  if (!path.startsWith(root) || !existsSync(path)) { res.writeHead(404); res.end(); return; }
  res.writeHead(200, { 'content-type': types[extname(path)] ?? 'application/octet-stream' });
  res.end(readFileSync(path));
}).listen(0, '127.0.0.1');
await new Promise((ok) => server.once('listening', ok));
const port = server.address().port;

const index = JSON.parse(readFileSync(join(lib, 'index.json'), 'utf8'));
const names = process.argv.length > 2 ? process.argv.slice(2)
  : index.filter((a) => !a.hidden && !existsSync(join(lib, 'icons', `${a.name}.png`))).map((a) => a.name);
mkdirSync(join(lib, 'icons'), { recursive: true });
const browser = await launch();
const page = await browser.newPage({ viewport: { width: 128, height: 128 }, deviceScaleFactor: 1 });
page.on('pageerror', (e) => console.error('pageerror', e.message));
await page.goto(`http://127.0.0.1:${port}/scripts/library_icons.html`);
await page.waitForFunction(() => window.ready === true);
for (const name of names) {
  // the sign_* assets of the earlier library show their face along -z (pipeline/heroes/src/segni_stradali.py):
  // seen from the other side, like the rest from the +z side
  const url = await page.evaluate(([u, back]) => window.renderIcon(u, back), [`/assets/library/${name}.glb`, name.startsWith('sign_')]);
  writeFileSync(join(lib, 'icons', `${name}.png`), Buffer.from(url.split(',')[1], 'base64'));
  console.log(name);
}
await browser.close();
server.close();
