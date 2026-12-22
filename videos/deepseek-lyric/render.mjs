// Renders index.html to MP4 and muxes the song's audio stream untouched.
//   node render.mjs out.mp4 --song original.mp4 [--k 1] [--workers 4]      full render (k = resolution multiplier)
//   node render.mjs sheet.png --frames 1,46,99 [--cols 6] [--w 300]        contact sheet for checking
import { createRequire } from 'node:module';
import { spawn } from 'node:child_process';
import { writeFileSync, rmSync, mkdtempSync } from 'node:fs';
import { tmpdir } from 'node:os';
import path from 'node:path';
import { pathToFileURL, fileURLToPath } from 'node:url';
const { chromium } = createRequire(import.meta.url)('playwright');
const [out, ...rest] = process.argv.slice(2), opt = (n, d) => { const i = rest.indexOf('--' + n); return i < 0 ? d : rest[i + 1]; };
const here = path.dirname(fileURLToPath(import.meta.url)), k = +opt('k', 1), workers = +opt('workers', 4), tmp = mkdtempSync(path.join(tmpdir(), 'dsl-'));
const ff = (args, input) => new Promise((res, rej) => { const p = spawn('ffmpeg', ['-v', 'error', '-y', ...args], { stdio: [input ? 'pipe' : 'ignore', 'inherit', 'inherit'] }); p.on('close', c => c ? rej(new Error('ffmpeg exit ' + c)) : res()); if (input) input(p.stdin); });
const browser = await chromium.launch();
async function open() {
  const page = await browser.newPage(); page.on('pageerror', e => { console.error('page error:', e.message); process.exitCode = 1; });
  await page.goto(pathToFileURL(path.join(here, 'index.html')).href + '?render&k=' + k); await page.evaluate(() => window.ready);
  const bad = await page.evaluate(() => [...document.fonts].filter(f => f.status !== 'loaded').map(f => f.family)); if (bad.length) throw new Error('fonts not loaded: ' + bad);
  return page;
}
const grab = async (page, f) => Buffer.from(await page.evaluate(f => { drawFrame(f); return document.getElementById('c').toDataURL('image/png').slice(22); }, f), 'base64');
const V = await (async () => { const p = await open(), v = await p.evaluate(() => VIDEO); await p.close(); return v; })();
if (opt('frames')) {
  const list = opt('frames').split(',').flatMap(x => { const m = /^(\d+)-(\d+)(?:\/(\d+))?$/.exec(x); if (!m) return [+x]; const a = []; for (let i = +m[1]; i <= +m[2]; i += +(m[3] || 1)) a.push(i); return a; });
  const cols = +opt('cols', 6), w = +opt('w', 300); let next = 0;
  await Promise.all(Array.from({ length: Math.min(workers, list.length) }, async () => { const page = await open(); for (let i; (i = next++) < list.length;) writeFileSync(`${tmp}/${String(i).padStart(4, '0')}.png`, await grab(page, list[i])); }));
  const lab = list.map((f, i) => `drawtext=text='${f}':x=6:y=h-30:fontsize=24:fontcolor=black:box=1:boxcolor=white@0.7:enable='eq(n,${i})'`).join(',');
  await ff(['-framerate', '1', '-i', `${tmp}/%04d.png`, '-vf', `scale=${w}:-1,${lab},tile=${cols}x${Math.ceil(list.length / cols)}`, '-frames:v', '1', out]);
} else {
  const N = V.frames, per = Math.ceil(N / workers), t0 = Date.now(); let done = 0;
  await Promise.all(Array.from({ length: workers }, async (_, w) => {
    const page = await open();
    await ff(['-f', 'image2pipe', '-framerate', String(V.fps), '-c:v', 'png', '-i', '-', '-vf', 'scale=out_color_matrix=bt709:out_range=tv,format=yuv420p', '-c:v', 'libx264', '-preset', 'slow', '-crf', '12', '-bf', '0', '-g', '30', '-colorspace', 'bt709', '-color_primaries', 'bt709', '-color_trc', 'bt709', `${tmp}/s${w}.mp4`], async pipe => {
      for (let f = w * per + 1; f <= Math.min(N, (w + 1) * per); f++) { if (!pipe.write(await grab(page, f))) await new Promise(r => pipe.once('drain', r)); if (++done % 60 === 0) console.log(`${done}/${N}  ${((Date.now() - t0) / 1000).toFixed(0)}s`); }
      pipe.end();
    });
  }));
  writeFileSync(`${tmp}/l.txt`, Array.from({ length: workers }, (_, w) => `file '${tmp}/s${w}.mp4'`).join('\n'));
  const song = opt('song');
  await ff(['-f', 'concat', '-safe', '0', '-i', `${tmp}/l.txt`, ...(song ? ['-i', song, '-map', '0:v', '-map', '1:a:0', '-c:a', 'copy'] : []), '-c:v', 'copy', '-movflags', '+faststart', out]);
  console.log('done', out, ((Date.now() - t0) / 1000).toFixed(0) + 's');
}
await browser.close(); rmSync(tmp, { recursive: true });
