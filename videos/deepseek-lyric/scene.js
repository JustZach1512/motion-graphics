/* scene.js - "They call me DEEPSEEK": the choreography. seek(t) draws any frame from its time alone.

   frame  time   lyric                      whale
   1      0.00                              giant logo off the left edge, tail wagging
   16     0.50   They                       logo jumps closer on each word (cut + scale pop)
   46     1.50   DEEPSEEK                   slams in, spouts, belly opens into a face: smug, then winks
   84     2.77   Trained on OODLES of text  sweatband, squats on the beat, letters pour into the blowhole
   136    4.50   I predict what comes next  floats with eyes shut; the grey autocomplete is its thought bubble
   214    7.10   L / L / M                  back to the bare logo, one pose per letter
   253    8.40   DEEPSEEK                   slams in again: laughing, star-eyed, smug
   301   10.00   With incredible SPEED      winds up, speed lines, full loop with dizzy eyes
   358   11.90   I give the answers         sings (mouth follows the voice), notes float up
   388   12.90                              winks at "you need"
   406   13.50                              eyes wide, big breath
   415   13.80   They call me DEEPSEEK      colour changes every beat (12.8 f), whale dances, camera pulls out
   529   17.60                              wall of whales wrapping round a cylinder until 615                       */
(function () {
const { clamp, lerp, ss, hash, noise, rng, TAU, drawWhale, whaleXf, spout, drop, poly, blowhole, FACE } = window.U, TY = window.TY;
const W = 1058, H = 1382, FPS = 30, FRAMES = 615;
window.VIDEO = { w: W, h: H, fps: FPS, frames: FRAMES, duration: FRAMES / FPS };

const BLUE = '#4D6BFE', LINE = '#1B1618', GHOST = '#D9D6DC', WATER = '#7FD0F5';
const WHITE = { bg: '#FCFCFC', paper: '#FFFFFF', ink: BLUE, line: LINE, water: WATER, hi: '#fff' };
const PAL = [ // backgrounds keep the original's order; every ink is a blue
  { bg: '#F1FD93', paper: '#F1FD93', ink: '#2F50FF', line: LINE, water: '#7FD0F5', hi: '#fff' },
  { bg: '#FF7DAE', paper: '#FF7DAE', ink: '#1E38E2', line: LINE, water: '#C9F0FF', hi: '#fff' },
  { bg: '#94FAF8', paper: '#94FAF8', ink: '#2F55FF', line: LINE, water: '#FFFFFF', hi: '#7FD0F5' },
  { bg: '#A98BFF', paper: '#A98BFF', ink: '#1A2EC2', line: LINE, water: '#C9F0FF', hi: '#fff' },
];
const CUTS = [415, 427, 440, 453, 466, 479, 491, 504, 517, 530, 543, 555, 568, 581, 594, 607]; // colour cuts, frame-exact from the original
const BEAT = 12.816, B0 = 415;                                                                 // 140.4 bpm

const seg = (f, a, b) => clamp((f - a) / (b - a));
const eo = x => 1 - Math.pow(1 - clamp(x), 3), eio = x => { x = clamp(x); return x < .5 ? 4 * x * x * x : 1 - Math.pow(-2 * x + 2, 3) / 2; };
const pop = (f, f0, tau) => f < f0 ? 0 : Math.exp(-(f - f0) / tau);
const spring = (t, w = .85, z = .42) => { if (t <= 0) return 0; const d = w * Math.sqrt(1 - z * z); return 1 - Math.exp(-z * w * t) * (Math.cos(d * t) + z * w / d * Math.sin(d * t)); };
const vox = f => { const i = clamp(Math.floor(f) - 1, 0, FRAMES - 1); return +VOX[i] / 9; };
const mouth = f => clamp(.65 * vox(f) + .35 * vox(f + 1) + .05);
const beatOf = f => { const n = Math.floor((f - B0) / BEAT + 1e-6); return [n, (f - B0) - n * BEAT]; };   // beat number, frames since it hit
/* landing squash on the beat, airborne before the next one */
const hop = (f, A) => { const [, u] = beatOf(f), sq = Math.exp(-u / 1.9) * Math.cos(u * .75), air = u > 5.2 ? Math.sin(Math.PI * (u - 5.2) / (BEAT - 5.2)) : 0; return { y: -A * air, sy: 1 - .12 * sq + .045 * air, sx: 1 + .10 * sq - .03 * air }; };
const sway = (f, a) => { const [n, u] = beatOf(f), s = n % 2 ? 1 : -1; return a * lerp(-s, s, spring(u)); };

const PUNCH = [[46, .062, 2.6], [99, .055, 2.6], [253, .062, 2.6], [319, .05, 2.4], [324, .04, 2.6], [376, .025, 2.4], [459, .055, 2.6]];
const punch = f => PUNCH.reduce((s, [a, k, t]) => s + k * pop(f, a, t), 1);

/* ---------- props ---------- */
function sweat(ctx, f, P, C) { // three streams off the sweatband, arcing out and down
  const at = whaleXf(P), L = at([FACE.x - FACE.r * 1.1, FACE.y - FACE.r * .55]), R = at([FACE.x + FACE.r * 1.12, FACE.y - FACE.r * .62]);
  [[L, -1, 0, 13, 250, 150], [L, -1, 6.5, 13, 170, 205], [R, 1, 3, 13, 230, 190], [R, 1, 9.5, 13, 330, 130]].forEach(([o, s, ph, per, vx, vy], i) => {
    const u = ((f + ph) % per) / per, c = Math.floor((f + ph) / per), j = .82 + .3 * (hash(c, i, 3) * .5 + .5);
    if (f - u * per < 84) return;
    const x = o[0] + s * vx * j * u, y = o[1] - vy * j * u * 1.5 + 330 * u * u, a = Math.atan2(-vy * j * 1.5 + 660 * u, s * vx * j);
    drop(ctx, x, y, 27 * ss(0, .15, u) * (1 - ss(.8, 1, u)), a, C.water, C.hi);
  });
}
const GLYPHS = [...'Ab7深?{e度Zm#求&R索3x文}gQ字!k@5'], GF = ['Anton', 'Kalam', 'Elite', 'Fjalla', 'Gaegu', 'Marker', 'PatrickHand', 'Iceland'];
function textRain(ctx, f, P, C) { // the letters of "OODLES of text" pour into the blowhole
  const o = whaleXf(P)([blowhole[0], blowhole[1] + .9]);
  for (let i = 0; i < 42; i++) {
    const g = GLYPHS[i % GLYPHS.length], t0 = 100 + i * .86, D = 13 + 3 * hash(i, 1, 4), u = (f - t0) / D; if (u <= 0 || u >= 1) continue;
    const x0 = 529 + 455 * ((i * .618034 % 1) * 2 - 1), y0 = 520, e = u * u, x = lerp(x0, o[0], Math.pow(u, 1.5)), y = lerp(y0, o[1], e), k = ss(0, .22, u) * (1 - .72 * ss(.62, 1, u));
    ctx.save(); ctx.translate(x, y); ctx.rotate(hash(i, 3, 2) * (.5 + 2.6 * u)); ctx.scale(k, k); ctx.fillStyle = C.ink;
    ctx.font = `86px ${/[A-Za-z0-9?{}#&!@]/.test(g) ? GF[i % GF.length] : 'KuaiLe'}`; ctx.textAlign = 'center'; ctx.textBaseline = 'middle'; ctx.fillText(g, 0, 0); ctx.restore();
  }
}
function blobCircle(ctx, x, y, r, b, s, col) { if (r < .5) return; const a = []; for (let i = 0; i < 26; i++) { const t = TAU * i / 26, q = r * (1 + .07 * noise(Math.cos(t) * 1.6 + 5, Math.sin(t) * 1.6 + 5, s * 9 + b)); a.push([x + Math.cos(t) * q, y + Math.sin(t) * q]); } poly(ctx, a); ctx.fillStyle = col; ctx.fill(); }
function thought(ctx, f, b) { // trail of bubbles from its head up to the grey autocomplete text
  [[384, 672, 15, 146], [404, 600, 25, 148], [452, 512, 38, 150]].forEach(([x, y, r, t0], i) => { const k = spring(f - t0, .95, .45) * (1 - ss(166 + (2 - i) * 1.5, 169 + (2 - i) * 1.5, f)); if (f >= t0 && k > 0) blobCircle(ctx, x + 3 * Math.sin(f * .16 + i), y + 5 * Math.sin(f * .2 + i * 1.4), r * k, b, i + 3, GHOST); });
}
function ghostText(ctx, f, C) {
  ctx.fillStyle = GHOST;
  if (f >= 150 && f < 159) TY.put(ctx, 'PatrickHand', 'comes', 299, 407, 330, 90);
  if (f >= 150 && f < 166) TY.put(ctx, 'PatrickHand', 'next', 775, 397, 240, 110);
  ctx.fillStyle = C.ink;                                                            // the caret accepts one word at a time
  if (f >= 151 && f < 159) ctx.fillRect(112, 300, 7, 126);
  if (f >= 159 && f < 166) ctx.fillRect(628, 290, 7, 126);
}
function speedLines(ctx, d, k, C) { // redrawn on every drawing; longer behind the whale
  const r = rng(900 + d * 31); ctx.strokeStyle = C.ink; ctx.lineCap = 'round';
  for (const side of [0, 1]) for (let i = 0; i < 7; i++) {
    const y = 620 + (i + r()) * 103, len = (side ? 90 + r() * 170 : 60 + r() * 120) * k, off = r() * 26, x = side ? W - len + off : len - off;
    ctx.lineWidth = 6 + r() * 6; ctx.beginPath(); ctx.moveTo(side ? W + 20 : -20, y); ctx.quadraticCurveTo(side ? W - len * .5 : len * .5, y + (r() - .5) * 8, x, y + (r() - .5) * 8); ctx.stroke();
  }
}
function note(ctx, x, y, s, rot, two, col) {
  ctx.save(); ctx.translate(x, y); ctx.rotate(rot); ctx.scale(s, s); ctx.fillStyle = ctx.strokeStyle = col; ctx.lineCap = ctx.lineJoin = 'round'; ctx.lineWidth = 9;
  const head = (hx, hy) => { ctx.save(); ctx.translate(hx, hy); ctx.rotate(-.35); ctx.beginPath(); ctx.ellipse(0, 0, 20, 15, 0, 0, TAU); ctx.fill(); ctx.restore(); };
  head(0, 0); ctx.beginPath(); ctx.moveTo(16, -4); ctx.lineTo(18, -78);
  if (two) { ctx.lineTo(76, -92); ctx.lineTo(74, -16); ctx.stroke(); ctx.lineWidth = 15; ctx.beginPath(); ctx.moveTo(18, -74); ctx.lineTo(76, -88); ctx.stroke(); head(58, -12); }
  else { ctx.quadraticCurveTo(24, -52, 48, -44); ctx.quadraticCurveTo(54, -34, 44, -20); ctx.stroke(); }
  ctx.restore();
}
function notes(ctx, f, C) {
  [[361, 118, 775, 0, 190], [369, 948, 735, 1, 215], [376, 96, 770, 1, 190], [384, 992, 740, 0, 215], [391, 128, 775, 0, 190]].forEach(([t0, x, y, two, rise], i) => { const u = (f - t0) / 22; if (u <= 0 || u >= 1) return; const s = spring(f - t0, .8, .5) * (1 - ss(.72, 1, u)); note(ctx, x + 16 * Math.sin(u * 7 + i), y - rise * (.6 * eo(u) + .5 * u), s * 1.05, .22 * Math.sin(f * .28 + i), two, C.ink); });
}

/* ---------- one whale, verse by verse ---------- */
const INTRO = [ // f0, x, y, scale, tilt from, tilt to
  [1, 62, 700, 67, -.13, .05], [9, 170, 560, 35, .15, .05], [16, 178, 800, 41, -.15, -.03], [24, 478, 905, 20, .15, .05], [31, 452, 905, 28, -.13, -.03], [39, 520, 905, 18.5, .10, .0]];
const LLM = [[214, 529, 975, 28.5, -.20, -.10], [223, 529, 975, 18, .06, .0], [229, 529, 975, 28.5, .18, .08], [238, 529, 975, 18, -.06, .0], [244, 529, 975, 28.5, -.16, -.06]];
function cutPose(list, f, fd, end) {
  let i = 0; while (i + 1 < list.length && f >= list[i + 1][0]) i++;
  const [f0, x, y, s, r0, r1] = list[i], f1 = (list[i + 1] || [end])[0], u = (f - f0) / (f1 - f0), k = 1 + .15 * pop(f, f0, 1.7);
  const crouch = i === list.length - 1 ? ss(end - 4, end - 1, f) : 0; // gathers itself before the slam
  return { x, y: y + crouch * 12, s: s * k, rot: lerp(r0, r1, eo(u)), sx: 1 + .10 * crouch, sy: 1 - .16 * crouch, tail: .30 * Math.sin((fd - f0) * .62) + .04, fluke: .28 * Math.sin((fd - f0) * .62 - .9), fin: .25 * Math.sin(fd * .5), face: 0 };
}
const opening = (fi, f0) => { const k = [0, 0, .42, .78, 1.12, 1.06][fi - f0]; return k === undefined ? 1 : k; };  // belly -> face, like the original's hole opening in the flower

function solo(f) { // pose and side effects for the frames with a single whale
  const fi = Math.floor(f + 1e-6), d = Math.floor((fi - 1) / 3), b = d % 3, fd = 1 + d * 3, [n, u] = beatOf(f), wag = a => a * Math.sin(TAU * (fd - B0) / BEAT);
  const P = { x: 529, y: 985, s: 33, rot: 0, sx: 1, sy: 1, b, seed: 1, face: 1, exp: 'smug', tail: wag(.22), fluke: .22 * Math.sin(TAU * (fd - B0) / BEAT - .9), fin: .28 * Math.sin(TAU * (fd - B0) / BEAT * 1 + 1) }, fx = {};
  if (f < 46) Object.assign(P, cutPose(INTRO, f, fd, 46));
  else if (f < 84) {
    const h = hop(f, 26); Object.assign(P, { s: 33 * (1 + .25 * pop(f, 46, 2.7)), y: 985 + h.y * ss(56, 60, f), sx: h.sx, sy: h.sy, rot: sway(f, .05) * ss(52, 60, f), face: opening(fi, 46), exp: f < 54 ? 'blank' : f < 70 ? 'smug' : 'wink', lookX: sway(f, .07) });
    if (f < 52) P.sx = P.sy = 1; fx.spout = [(f - 47) / 26, 1];
  } else if (f < 136) {
    const v = Math.max(0, Math.sin(TAU * (f - B0) / BEAT - .6)), hold = Math.pow(v, .7); // squats: strain up, drop on the beat
    Object.assign(P, { y: 1000, s: 32.2 * (1 + .055 * ss(108, 134, f)), sy: .90 + .15 * hold, sx: 1.07 - .10 * hold, x: 529 + 5 * hash(d, 1, 6) * hold, rot: .03 * hash(d, 2, 6), exp: 'effort', band: 1, ribbon: .3 * Math.sin(fd * .7), tail: .16 + .16 * hash(d, 4, 1), fluke: .2 * hash(d, 5, 1), fin: -.35 + .5 * hold, lookY: -.03 }); fx.sweat = fx.rain = true;
  } else if (f < 214) {
    const w = TAU * (f - B0) / (BEAT * 2), nod = .10 * (pop(f, 159, 3) + pop(f, 166, 3.4));
    Object.assign(P, { y: 985 + 15 * Math.sin(w), rot: .045 * Math.sin(w * .5 + .6) - nod, tail: .20 * Math.sin(TAU * (fd - B0) / (BEAT * 2)), fluke: .22 * Math.sin(TAU * (fd - B0) / (BEAT * 2) - 1), fin: .2 * Math.sin(w + 1), exp: f < 187 ? 'zen' : 'smug', sy: 1 + .02 * Math.sin(w + 1) });
    if (f < 144) { P.band = 1; fx.sweat = f < 141; } fx.band = seg(f, 143.5, 157);
    fx.think = true; if (f >= 190) { const h = hop(f, 16); P.sx = h.sx; P.sy = h.sy; P.y = 985 + h.y; }
    if (f >= 208) { P.exp = 'blank'; P.face = 1 - ss(210, 214, f); }
  } else if (f < 253) Object.assign(P, cutPose(LLM, f, fd, 253));
  else if (f < 301) {
    const h = hop(f, 34); Object.assign(P, { s: 33 * (1 + .24 * pop(f, 253, 2.7)), y: 1022 + h.y * ss(259, 262, f), sx: h.sx, sy: h.sy, rot: sway(f, .10) * ss(258, 262, f), face: opening(fi, 253), exp: f < 258 ? 'blank' : f < 274 ? 'happy' : f < 287 ? 'star' : 'cool', mouth: f < 274 ? .45 + .55 * mouth(f) : 1 });
    if (f < 258) P.sx = P.sy = 1; fx.spout = f < 274 ? [(f - 254) / 26, 2] : [(f - 287) / 26, 3];
  } else if (f < 358) {
    const wind = ss(301, 316, f) * (1 - ss(317.5, 320, f)), go = ss(317.5, 320, f), a = TAU * eio((f - 324) / 32), fast = .07 + .20 * Math.sin(fd * 1.15);
    Object.assign(P, { s: 32 - 1.4 * ss(322, 327, f) * (1 - ss(352, 357, f)), x: 529 + 46 * wind - 26 * go * (1 - ss(350, 357, f)) + 46 * Math.sin(a), y: 990 + 10 * wind - 26 * (1 - Math.cos(a)), rot: .13 * wind - .05 * go * (1 - ss(350, 357, f)) + a, sx: 1 + .07 * wind + .05 * go * (1 - ss(330, 350, f)), sy: 1 - .09 * wind - .03 * go * (1 - ss(330, 350, f)),
      exp: f < 319 ? 'effort' : f < 327 ? 'grit' : 'dizzy', tail: f < 318 ? .10 - .28 * wind : fast, fluke: f < 318 ? .2 * wind : .24 * Math.sin(fd * 1.15 - 1) + .05, fin: f < 318 ? .3 * wind : .5 * Math.sin(fd * 1.4) });
    if (f >= 319 && f < 356) fx.speed = ss(318, 321, f) * (1 - ss(352, 356, f)); fx.d = d;
  } else {
    const w = TAU * (f - B0) / (BEAT * 2), m = mouth(f), out = ss(400, 405, f), br = ss(404, 413, f);
    Object.assign(P, { x: 529 + 24 * Math.sin(w) * (1 - out), rot: .07 * Math.sin(w) * (1 - out), y: 985 - 6 * m, s: 33 * (1 + .015 * m + .07 * br), sy: 1 + .02 * m + .05 * br, exp: f < 388 ? 'sing' : f < 406 ? 'wink' : 'wow', mouth: f < 406 ? m : .15 + .85 * br, tail: wag(.2) * (1 - br) - .15 * br, headTilt: .06 * Math.sin(w), lookX: .09 * Math.sin(w) * (1 - out) });
    fx.notes = true;
  }
  return [P, fx, b, d, fi];
}

/* ---------- the wall of whales ---------- */
const CELL = [[415, 730], [427, 715], [440, 700], [453, 690], [466, 600], [479, 535], [491, 470], [504, 425], [517, 395], [530, 368], [543, 345], [555, 334], [568, 324], [581, 315], [594, 307], [607, 300], [620, 294]];
const cellAt = f => { let i = 0; while (i + 1 < CELL.length && f >= CELL[i + 1][0]) i++; const p = CELL[Math.max(0, i - 1)][1], c = CELL[i][1], nx = (CELL[i + 1] || CELL[i])[1]; return lerp(p, c, spring(f - CELL[i][0] + .8, .75, .62)) - (c - nx) * .16 * seg(f, CELL[i][0], (CELL[i + 1] || [620])[0]); };
const CAST = ['happy', 'smug', 'zen', 'wink', 'star', 'effort', 'love', 'cool', 'sing', 'tongue', 'wow', 'happy', 'dizzy', 'smug'];
function wall(ctx, f, C) {
  const fi = Math.floor(f + 1e-6), d = Math.floor((fi - 1) / 3), fd = 1 + d * 3, dx = cellAt(f), dy = dx * .80, s = dx * .80 / 24, [n, u] = beatOf(f);
  const move = spring(f - 465.2, .6, .7), ax = 529, ay = lerp(945, Math.max(690, 508 + 13.4 * s), f < 465.2 ? 0 : move);   // the first row always clears the words
  // cylinder: the wall wraps round a column whose waist narrows, the overhang shows its pale mirror image
  const bendK = ss(498, 612, f), R = y => (W / 2) * (1.10 - .10 * ss(498, 530, f)) - 92 * bendK * Math.pow(Math.sin(Math.PI * clamp((y + 90) / (H + 180))), .8) - 7 * bendK * Math.sin(y * .011 + fd * .05);
  const map = f < 498 ? null : (x, y) => { const r = R(y), q = (x - W / 2) / r, k = lerp(q, Math.abs(q) < 1.5708 ? Math.sin(q) : Math.sign(q) * (1 + (Math.abs(q) - 1.5708) * .02), ss(498, 540, f)); return [W / 2 + r * k, y]; };
  const cells = [], rows = Math.ceil(H / dy) + 1, cols = Math.ceil(W * .8 / dx) + 2;
  for (let r = -rows; r <= rows; r++) for (let c = -cols; c <= cols; c++) {
    const odd = ((r % 2) + 2) % 2, x = ax + (c + odd * .5) * dx, y = ay + r * dy;
    if (x < -W * .55 || x > W * 1.55 || y < -dy || y > H + dy) continue;
    if (f < 529 && r < 0) continue;                       // rows above the first one wait until the words leave
    const id = r * 31 + c * 7 + 500, main = r === 0 && c === 0, born = r === 0 ? 0 : r > 0 ? 466 : 529;
    cells.push({ x, y, r, c, id, main, grow: born ? spring(f - born - (Math.abs(c) + Math.abs(r)) * .7 + .8, .8, .5) : 1 });
  }
  const one = (q, M) => {
    const { x, y, r, c, id, main } = q; if (q.grow < .02) return;
    const h = hop(f, dx * .055), dir = (n + r + c) % 2 ? 1 : -1, turn = main ? 0 : Math.floor((n + (id % 5)) / 4) % 2, prev = main ? 0 : Math.floor((n - 1 + (id % 5)) / 4) % 2;
    const spin = turn !== prev && u < 4 ? Math.abs(Math.cos(Math.PI * (u + .5) / 4.5)) : 1, face = turn !== prev && u < 2 ? prev : turn; // quick paper-flip when a whale turns round
    const step = main ? Math.floor((n) / 2) : Math.floor((n + id % 3) / 3), ex = main ? ['happy', 'star', 'happy', 'wink', 'love', 'happy', 'cool', 'star', 'happy'][clamp(step, 0, 8)] : CAST[((id * 5 + step * 3) % CAST.length + CAST.length) % CAST.length];
    const px = M ? M(x, y)[0] : x, sq = M ? clamp(Math.sqrt(Math.max(0, 1 - ((px - W / 2) / R(y)) ** 2)) + .18, .35, 1) : 1, w = TAU * (fd - B0) / BEAT + id;
    const P = { x, y: y + h.y, s: s * q.grow, rot: .15 * lerp(-dir, dir, spring(u)), sx: h.sx * Math.max(.16, spin), sy: h.sy, flip: face, b: d + id, seed: id % 23, face: 1, exp: ex, mouth: main ? .25 + .75 * mouth(f) : clamp(.3 + .7 * mouth(f)), tail: .05 + .21 * Math.sin(w), fluke: .22 * Math.sin(w - .9), fin: .35 * Math.sin(w + 1), band: ex === 'effort', ribbon: .3 * Math.sin(w * 2), map: M, squeeze: lerp(1, sq, .75), lineK: 1.06 };
    const jet = main ? n % 2 === 0 : ((n * 3 + id * 5) % 7) === 0;
    if (jet && s > 7 && (f >= 529 || r > 0 || main && n < 4)) { const o = whaleXf({ ...P, map: null })(blowhole), kk = u / BEAT * .96; if (M) { ctx.save(); const a = M(o[0], o[1]), k = clamp(sq, .3, 1); ctx.translate(a[0], a[1]); ctx.scale(k, 1); spout(ctx, [0, 0], P.rot * .6, P.s * 1.15, kk, P.b % 3, id, C.water, s > 11 ? C.hi : null); ctx.restore(); } else spout(ctx, o, P.rot * .6, P.s * 1.15, kk, P.b % 3, id, C.water, s > 11 ? C.hi : null); }
    drawWhale(ctx, P, C);
  };
  if (!map) { cells.forEach(q => one(q, null)); return; }
  // main face of the column
  const edge = (sgn, pad) => { const a = []; for (let y = -10; y <= H + 10; y += 24) a.push([W / 2 + sgn * (R(y) + pad), y]); return a; };
  const inside = edge(-1, 0).concat(edge(1, 0).reverse());
  ctx.save(); poly(ctx, inside); ctx.clip(); cells.forEach(q => one(q, map)); ctx.restore();
  // pale mirrored overhang on both sides
  if (R(H / 2) < W / 2 - 1) {
    ctx.save(); ctx.beginPath(); ctx.rect(0, 0, W, H); inside.slice().reverse().forEach((p, i) => i ? ctx.lineTo(p[0], p[1]) : ctx.moveTo(p[0], p[1])); ctx.closePath(); ctx.clip('evenodd');
    const refl = (x, y) => { const p = map(x, y), r = R(y), g = p[0] < W / 2 ? -1 : 1, e = W / 2 + g * r; return [e + g * Math.abs(e - p[0]) * 2.6, y]; };
    const near = cells.filter(q => Math.abs(map(q.x, q.y)[0] - W / 2) > R(q.y) * .62); near.forEach(q => one(q, refl));
    ctx.globalAlpha = 1; ctx.fillStyle = C.bg; ctx.globalAlpha = .42; ctx.fillRect(0, 0, W, H); ctx.fillStyle = '#fff'; ctx.globalAlpha = .26; ctx.fillRect(0, 0, W, H); ctx.restore();
  }
}

/* ---------- frame ---------- */
const cv = document.getElementById('c'), ctx = cv.getContext('2d');
let K = 1;
window.setScale = k => { K = k; cv.width = Math.round(W * k); cv.height = Math.round(H * k); };
window.drawFrame = f => { // f: 1-based frame number, may be fractional
  const fi = Math.floor(f + 1e-6), ci = CUTS.reduce((a, c, i) => fi >= c ? i : a, -1), C = ci < 0 ? WHITE : PAL[ci % 4];
  ctx.setTransform(K, 0, 0, K, 0, 0); ctx.globalAlpha = 1; ctx.fillStyle = C.bg; ctx.fillRect(0, 0, W, H);
  const z = punch(f); ctx.translate(W / 2, H / 2); ctx.scale(z, z); ctx.translate(-W / 2, -H / 2);
  if (ci >= 0) wall(ctx, f, C);
  else {
    const [P, fx, b, d] = solo(f);
    if (fx.speed) speedLines(ctx, d, fx.speed, C);
    if (fx.rain) textRain(ctx, f, P, C);
    if (fx.think) { thought(ctx, f, b); ghostText(ctx, f, C); }
    if (fx.spout) spout(ctx, whaleXf(P)(blowhole), P.rot * .7 - .03, P.s * (f < 84 ? 1.12 : .94), fx.spout[0], b, fx.spout[1], C.water, C.hi);
    drawWhale(ctx, P, C);
    if (fx.band > 0 && fx.band < 1) { // pops off, spins over the tail and leaves the frame
      const g = fx.band, o = whaleXf(P)([FACE.x, FACE.y - FACE.r * .8]); ctx.save(); ctx.translate(o[0] + 800 * g, o[1] - 1150 * g + 1060 * g * g); ctx.rotate(3.4 * g); ctx.translate(-o[0], -o[1]); window.U.bandOnly(ctx, { ...P, ribbon: .5 * Math.sin(f * 1.3) }); ctx.restore();
    }
    if (fx.sweat) sweat(ctx, f, P, C);
    if (fx.notes) notes(ctx, f, C);
  }
  TY.draw(ctx, fi, C.ink);
};
window.seek = t => window.drawFrame(clamp(Math.floor(t * FPS + 1e-4) + 1, 1, FRAMES));
})();
