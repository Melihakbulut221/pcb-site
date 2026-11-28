// Make a short looping video of each board turning once, from the model.glb that
// export_kicad.py wrote. The home page plays these behind the site name.
//
//   node tools/make_loop.mjs            every project that has public/p/<slug>/model.glb
//   node tools/make_loop.mjs <slug>     one project
//
// Needs: puppeteer-core (PUPPETEER_DIR = a folder whose node_modules has it),
// a Chrome or chrome-headless-shell binary (CHROME) and ffmpeg (FFMPEG, default "ffmpeg").
// model-viewer is loaded from jsdelivr, so the machine needs network access.
// Writes public/p/<slug>/loop.mp4 (1280x720, 12 s, no audio) and loop.jpg (first frame).
import { createRequire } from 'node:module';
import { spawn } from 'node:child_process';
import { createHash } from 'node:crypto';
import fs from 'node:fs';
import http from 'node:http';
import os from 'node:os';
import path from 'node:path';
import { fileURLToPath } from 'node:url';

const ROOT = path.resolve(path.dirname(fileURLToPath(import.meta.url)), '..');
const PUB = path.join(ROOT, 'public', 'p');
const { PUPPETEER_DIR, CHROME } = process.env;
const FFMPEG = process.env.FFMPEG || 'ffmpeg';
if (!PUPPETEER_DIR || !CHROME) {
  console.error('Set PUPPETEER_DIR and CHROME (see tools/deploy.sh and README).');
  process.exit(1);
}
const puppeteer = createRequire(path.join(PUPPETEER_DIR, 'package.json'))('puppeteer-core');

const W = 1280, H = 720, FPS = 30, SECONDS = 12;

// A loop is made again only when the board file changes (the GLB is rewritten on every export).
function boardKey(slug) {
  const src = JSON.parse(fs.readFileSync(path.join(PUB, slug, 'board.json'), 'utf8')).source;
  const pcb = path.join(ROOT, 'projects', slug, 'kicad', src);
  return fs.existsSync(pcb) ? createHash('sha1').update(fs.readFileSync(pcb)).digest('hex') : '';
}
const FRAMES = FPS * SECONDS;

const slugs = process.argv[2]
  ? [process.argv[2]]
  : fs.readdirSync(PUB).filter((s) => {
      if (!fs.existsSync(path.join(PUB, s, 'model.glb'))) return false;
      if (process.env.FORCE_LOOPS === '1' || !fs.existsSync(path.join(PUB, s, 'loop.mp4'))) return true;
      const key = path.join(PUB, s, 'loop.key');
      return !fs.existsSync(key) || fs.readFileSync(key, 'utf8') !== boardKey(s);
    });
if (!slugs.length) { console.log('  loops are up to date'); process.exit(0); }

const PAGE = `<!doctype html><html><head><meta charset="utf-8">
<style>html,body{margin:0;background:#0c0c0b;overflow:hidden}model-viewer{width:${W}px;height:${H}px;--poster-color:transparent}</style>
<script type="module" src="https://cdn.jsdelivr.net/npm/@google/model-viewer@3.5.0/dist/model-viewer.min.js"></script>
</head><body><model-viewer id="mv" src="model.glb" interaction-prompt="none" shadow-intensity="1.1" exposure="1.05"
 camera-orbit="0deg 62deg 90%" field-of-view="26deg" interpolation-decay="1"></model-viewer></body></html>`;

function serve(dir) {
  const srv = http.createServer((req, res) => {
    if (req.url === '/' || req.url.startsWith('/?')) { res.setHeader('content-type', 'text/html'); return res.end(PAGE); }
    const f = path.join(dir, path.basename(decodeURIComponent(req.url.split('?')[0])));
    if (!fs.existsSync(f)) { res.statusCode = 404; return res.end(); }
    res.setHeader('content-type', f.endsWith('.glb') ? 'model/gltf-binary' : 'application/octet-stream');
    fs.createReadStream(f).pipe(res);
  });
  return new Promise((ok) => srv.listen(0, '127.0.0.1', () => ok(srv)));
}

function ffmpeg(args) {
  return new Promise((ok, fail) => {
    const p = spawn(FFMPEG, args, { stdio: ['ignore', 'ignore', 'pipe'] });
    let err = '';
    p.stderr.on('data', (d) => (err += d));
    p.on('close', (c) => (c === 0 ? ok() : fail(new Error(err.slice(-800)))));
  });
}

const browser = await puppeteer.launch({
  executablePath: CHROME, headless: 'shell',
  args: ['--use-angle=swiftshader', '--enable-unsafe-swiftshader', '--ignore-gpu-blocklist', '--hide-scrollbars'],
});
try {
  for (const slug of slugs) {
    const dir = path.join(PUB, slug);
    const srv = await serve(dir);
    const tmp = fs.mkdtempSync(path.join(os.tmpdir(), 'loop-'));
    try {
      const pg = await browser.newPage();
      await pg.setViewport({ width: W, height: H, deviceScaleFactor: 1 });
      await pg.goto(`http://127.0.0.1:${srv.address().port}/`, { waitUntil: 'networkidle0' });
      await pg.waitForFunction(() => document.getElementById('mv')?.loaded === true, { timeout: 120000 });
      await new Promise((r) => setTimeout(r, 1500));
      for (let i = 0; i < FRAMES; i++) {
        const theta = (360 * i) / FRAMES;
        const phi = 62 + 4 * Math.sin((2 * Math.PI * i) / FRAMES);   // a slow nod, back where it started
        await pg.evaluate((o) => { const m = document.getElementById('mv'); m.cameraOrbit = o; m.jumpCameraToGoal(); }, `${theta}deg ${phi}deg 90%`);
        await pg.evaluate(() => new Promise((r) => requestAnimationFrame(() => requestAnimationFrame(r))));
        await pg.screenshot({ path: path.join(tmp, `f${String(i).padStart(4, '0')}.jpg`), type: 'jpeg', quality: 92 });
        if (i % 60 === 0) process.stdout.write(`\r  ${slug}: frame ${i}/${FRAMES}`);
      }
      await pg.close();
      await ffmpeg(['-y', '-framerate', String(FPS), '-i', path.join(tmp, 'f%04d.jpg'),
        '-c:v', 'libx264', '-pix_fmt', 'yuv420p', '-crf', '27', '-preset', 'slow', '-movflags', '+faststart', '-an',
        path.join(dir, 'loop.mp4')]);
      fs.copyFileSync(path.join(tmp, 'f0000.jpg'), path.join(dir, 'loop.jpg'));
      fs.writeFileSync(path.join(dir, 'loop.key'), boardKey(slug));
      const mb = (fs.statSync(path.join(dir, 'loop.mp4')).size / 1e6).toFixed(1);
      console.log(`\r  ${slug}: loop.mp4 ${mb} MB              `);
    } finally {
      srv.close();
      fs.rmSync(tmp, { recursive: true, force: true });
    }
  }
} finally {
  await browser.close();
}
