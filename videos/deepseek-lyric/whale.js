/* whale.js - the DeepSeek whale as a deformable, hand-drawn character.
   The official logo outline is sampled into points; every pose bends those points (tail, fluke, fin, squash),
   adds a 3-drawing "boil", and can morph the logo's belly into a white face with swappable expressions.
   Everything is a pure function of its arguments: no state is kept between frames. */
(function () {
const NS = 'http://www.w3.org/2000/svg';
const U = window.U = {};
const clamp = U.clamp = (x, a = 0, b = 1) => x < a ? a : x > b ? b : x;
const lerp = U.lerp = (a, b, k) => a + (b - a) * k;
const ss = U.ss = (a, b, x) => { x = clamp((x - a) / (b - a)); return x * x * (3 - 2 * x); };
const TAU = U.TAU = Math.PI * 2;
const hash = U.hash = (i, j, s) => { let h = (Math.imul(i, 374761393) + Math.imul(j, 668265263) + Math.imul(s, 974711)) | 0; h = Math.imul(h ^ (h >>> 13), 1274126177); return ((h ^ (h >>> 16)) >>> 0) / 4294967295 * 2 - 1; };
const noise = U.noise = (x, y, s) => { const i = Math.floor(x), j = Math.floor(y), a = x - i, b = y - j, u = a * a * (3 - 2 * a), v = b * b * (3 - 2 * b); return lerp(lerp(hash(i, j, s), hash(i + 1, j, s), u), lerp(hash(i, j + 1, s), hash(i + 1, j + 1, s), u), v); };
const rng = U.rng = s => () => (s = (s + 0x6D2B79F5) | 0, s = Math.imul(s ^ (s >>> 15), 1 | s), s ^= s + Math.imul(s ^ (s >>> 7), 61 | s), ((s ^ (s >>> 14)) >>> 0) / 4294967296);

/* ---------- logo geometry (24 x 24 grid) ---------- */
const OUTER = 'M23.748 4.482c-.254-.124-.364.113-.512.234-.051.039-.094.09-.137.136-.372.397-.806.657-1.373.626-.829-.046-1.537.214-2.163.848-.133-.782-.575-1.248-1.247-1.548-.352-.156-.708-.311-.955-.65-.172-.241-.219-.51-.305-.774-.055-.16-.11-.323-.293-.35-.2-.031-.278.136-.356.276-.313.572-.434 1.202-.422 1.84.027 1.436.633 2.58 1.838 3.393.137.093.172.187.129.323-.082.28-.18.552-.266.833-.055.179-.137.217-.329.14a5.526 5.526 0 01-1.736-1.18c-.857-.828-1.631-1.742-2.597-2.458a11.365 11.365 0 00-.689-.471c-.985-.957.13-1.743.388-1.836.27-.098.093-.432-.779-.428-.872.004-1.67.295-2.687.684a3.055 3.055 0 01-.465.137 9.597 9.597 0 00-2.883-.102c-1.885.21-3.39 1.102-4.497 2.623C.082 8.606-.231 10.684.152 12.85c.403 2.284 1.569 4.175 3.36 5.653 1.858 1.533 3.997 2.284 6.438 2.14 1.482-.085 3.133-.284 4.994-1.86.47.234.962.327 1.78.397.63.059 1.236-.03 1.705-.128.735-.156.684-.837.419-.961-2.155-1.004-1.682-.595-2.113-.926 1.096-1.296 2.746-2.642 3.392-7.003.05-.347.007-.565 0-.845-.004-.17.035-.237.23-.256a4.173 4.173 0 001.545-.475c1.396-.763 1.96-2.015 2.093-3.517.02-.23-.004-.467-.247-.588z';
const BELLY = 'M11.581 18c-2.089-1.642-3.102-2.183-3.52-2.16-.392.024-.321.471-.235.763.09.288.207.486.371.739.114.167.192.416-.113.603-.673.416-1.842-.14-1.897-.167-1.361-.802-2.5-1.86-3.301-3.307-.774-1.393-1.224-2.887-1.298-4.482-.02-.386.093-.522.477-.592a4.696 4.696 0 011.529-.039c2.132.312 3.946 1.265 5.468 2.774.868.86 1.525 1.887 2.202 2.891.72 1.066 1.494 2.082 2.48 2.914.348.292.625.514.891.677-.802.09-2.14.11-3.054-.614z';
const DOT = 'M12.581 11.56a.306.306 0 01.415-.287.302.302 0 01.2.288.306.306 0 01-.31.307.303.303 0 01-.304-.308z';
const PATCH = 'M15.691 13.156c-.2.081-.399.151-.59.16a1.245 1.245 0 01-.798-.254c-.274-.23-.47-.358-.552-.758a1.73 1.73 0 01.016-.588c.07-.327-.008-.537-.239-.727-.187-.156-.426-.199-.688-.199a.559.559 0 01-.254-.078c-.11-.054-.2-.19-.114-.358.028-.054.16-.186.192-.21.356-.202.767-.136 1.146.016.352.144.618.408 1.001.782.391.451.462.576.685.914.176.265.336.537.445.848.067.195-.019.354-.25.452z';

function sample(d, n) { const p = document.createElementNS(NS, 'path'); p.setAttribute('d', d); const L = p.getTotalLength(), a = []; for (let i = 0; i < n; i++) { const q = p.getPointAtLength(L * i / n); a.push([q.x, q.y]); } a.step = L / n; return a; }
function smooth(pts, sigma) { // gaussian along the contour: turns the crisp logo corners into marker-soft ones
  const n = pts.length, s = sigma / pts.step, r = Math.ceil(s * 3), out = [];
  for (let i = 0; i < n; i++) { let x = 0, y = 0, w = 0; for (let k = -r; k <= r; k++) { const g = Math.exp(-k * k / (2 * s * s)), p = pts[(i + k + n * 4) % n]; x += p[0] * g; y += p[1] * g; w += g; } out.push([x / w, y / w]); }
  return out;
}
const FACE = U.FACE = { x: 8.35, y: 12.35, r: 5.05 };           // where the face sits on the logo
const G = {};
function build() {
  G.outer = smooth(sample(OUTER, 420), 0.17);
  // tail weights follow the contour (not x/y), so the fluke tips always travel with the tail
  const near = (x, y) => { let b = 0, d = 1e9; G.outer.forEach((p, i) => { const e = (p[0] - x) ** 2 + (p[1] - y) ** 2; if (e < d) d = e, b = i; }); return b; };
  const N = G.outer.length, iA = near(17.4, 9.7), iD = near(13.2, 6.4), iC = near(17.0, 16.8), iB = near(20.1, 9.9);
  G.wTail = G.outer.map((_, i) => i <= iA ? 1 : i <= iD ? 1 - ss(iA - 6, iD, i) : i < iC ? 0 : i <= iB ? ss(iC, iB + 6, i) : 1);
  const jA = near(18.0, 8.7), jB = near(20.35, 9.0), jT = near(19.56, 6.45);
  G.wFluke = G.outer.map((_, i) => i <= jA ? 1 : i <= iA + 14 ? 1 - ss(jA, iA + 14, i) : i < iB - 22 ? 0 : i <= jB ? ss(iB - 22, jB, i) : 1);
  G.side = G.outer.map((p, i) => i > N - (N - jB) || i <= jT ? 1 : i <= jA ? -1 : 0);   // right / left lobe
  G.belly = smooth(sample(BELLY, 170), 0.1);
  G.dot = sample(DOT, 24); G.patch = smooth(sample(PATCH, 70), 0.06);
  // face circle with the same point count as the belly, start point chosen so the morph does not twist
  const n = G.belly.length; let best = 1e9;
  for (let dir of [1, -1]) for (let o = 0; o < n; o += 2) {
    let c = 0; for (let i = 0; i < n; i += 5) { const a = dir * TAU * (i + o) / n; c += (G.belly[i][0] - FACE.x - Math.cos(a) * FACE.r) ** 2 + (G.belly[i][1] - FACE.y - Math.sin(a) * FACE.r) ** 2; }
    if (c < best) { best = c; G.circ = G.belly.map((_, i) => { const a = dir * TAU * (i + o) / n; return [Math.cos(a), Math.sin(a)]; }); }
  }
}
build();

/* ---------- pose -> screen ----------
   pose: {x,y  stage px of the logo centre, s px per logo unit, rot rad, sx,sy squash, flip, b drawing index,
          tail, fluke, fin  bend angles, wave body wave, amp boil amount, face 0..1 (logo -> face), exp expression, ...} */
const rotAbout = (p, cx, cy, a) => { const c = Math.cos(a), s = Math.sin(a), x = p[0] - cx, y = p[1] - cy; return [cx + x * c - y * s, cy + x * s + y * c]; };
const JIT = [[-0.030, 1.012, 0.990], [0.034, 0.990, 1.012], [0.004, 1.004, 1.002]]; // per-drawing tilt and stretch, like the original's three drawings
function bend(p, P, i) { // i = index on the outer contour (belly and eye points pass none: they never move with the tail)
  let [x, y] = p;
  if (i !== undefined) {
    const wf = G.wFluke[i], wt = G.wTail[i];
    if (P.flap && G.side[i]) { const d = ss(.4, 4, Math.abs(p[0] - 19.5)); [x, y] = rotAbout([x, y], 19.5, 8.2, -G.side[i] * P.flap * d); } // lobes beat like wings
    if (wf && P.fluke) [x, y] = rotAbout([x, y], 19.1, 9.5, P.fluke * wf);   // the fluke lags behind the tail
    if (wt && P.tail) [x, y] = rotAbout([x, y], 17.9, 12.6, P.tail * wt);
  }
  if (P.fin) { const w = ss(15.9, 17.8, p[0]) * ss(16.4, 17.6, p[1]); if (w > 0) [x, y] = rotAbout([x, y], 16, 18.1, P.fin * w); }
  if (P.wave) y += P.wave * Math.sin((x - 4) * 0.33 + (P.wavePh || 0)) * ss(3, 22, x);
  return [x, y];
}
function makeXf(P) {
  const b = ((P.b || 0) % 3 + 3) % 3, amp = P.amp == null ? 1 : P.amp, j = JIT[b];
  const rot = (P.rot || 0) + j[0] * amp, sx = (P.sx || 1) * (1 + (j[1] - 1) * amp), sy = (P.sy || 1) * (1 + (j[2] - 1) * amp);
  const c = Math.cos(rot), s = Math.sin(rot), S = P.s, fl = P.flip ? -1 : 1, sd = (P.seed || 0) * 17 + b * 101;
  const xf = p => { // logo units -> stage px (after bending and boil)
    const dx = (p[0] - 12) * sx * fl, dy = (p[1] - 20) * sy + 8;   // squash from the bottom of the body
    const X = P.x + S * (dx * c - dy * s), Y = P.y + S * (dx * s + dy * c);
    return P.map ? P.map(X, Y) : [X, Y];
  };
  const boil = (p, k = 1) => { const A = 0.21 * amp * k; return [p[0] + A * (noise(p[0] * 0.36, p[1] * 0.36, sd) + 0.17 * noise(p[0] * 0.95, p[1] * 0.95, sd + 7)), p[1] + A * (noise(p[0] * 0.36 + 40, p[1] * 0.36, sd + 3) + 0.17 * noise(p[0] * 0.95 + 9, p[1] * 0.95, sd + 11))]; };
  return { xf, boil, b, sd };
}
U.whaleXf = P => { const T = makeXf(P); return p => T.xf(T.boil(bend(p, P))); };

const poly = U.poly = (ctx, pts, close = true) => { ctx.beginPath(); pts.forEach((p, i) => i ? ctx.lineTo(p[0], p[1]) : ctx.moveTo(p[0], p[1])); if (close) ctx.closePath(); };
function stroke(ctx, pts, w, col) { poly(ctx, pts, false); ctx.lineWidth = w; ctx.strokeStyle = col; ctx.lineCap = ctx.lineJoin = 'round'; ctx.stroke(); }

/* ---------- expressions ----------
   Strokes in face units (-1..1, y down). Same marker language as the original: jagged, round-capped, off-centre. */
const E = {};
const eyesUp = [[[-.68, -.12], [-.58, -.25], [-.40, -.25], [-.28, -.08]], [[.24, -.08], [.36, -.23], [.54, -.22], [.68, -.04]]];
const eyesDown = [[[-.70, -.16], [-.60, -.01], [-.42, .02], [-.27, -.15]], [[.20, -.15], [.34, .02], [.53, .01], [.68, -.17]]];
const dotEye = (x, y, r = .1) => ({ blob: [x, y, r, r * 1.25] });
E.blank = () => [];
E.smug = () => [...eyesUp, [[.24, -.52], [.40, -.64], [.58, -.55], [.55, -.38]], [[-.38, .32], [-.27, .47], [-.11, .45], [-.02, .31], [.08, .46], [.25, .45], [.35, .30]]];
E.effort = () => [[[-.66, -.22], [-.52, -.36], [-.34, -.30], [-.29, -.14], [-.43, -.02]], [[.30, -.20], [.46, -.36], [.64, -.24], [.65, -.06], [.50, .02]], [[-.56, .42], [-.28, .27], [-.02, .47], [.27, .30], [.54, .47]]];
E.zen = () => [...eyesDown, [[-.12, -.64], [0, -.78], [.15, -.77], [.25, -.62]], [[-.18, .40], [.20, .42]]];
E.sing = P => { const o = P.mouth == null ? 1 : P.mouth; return [...eyesDown, [[.02, -.66], [.16, -.79], [.32, -.74], [.38, -.58]], { blob: [.01, .40, .17 + .07 * o, .05 + .23 * o] }]; };
E.happy = P => { const o = P.mouth == null ? 1 : P.mouth, h = .12 + .36 * o; return [...eyesUp, { mouthD: [0, .16, .44, h] }]; };
E.wink = () => [[[-.68, -.12], [-.58, -.25], [-.40, -.25], [-.28, -.08]], [[.62, -.30], [.30, -.14], [.62, .02]], [[-.34, .28], [-.18, .44], [.06, .47], [.30, .34]]];
E.wow = P => { const o = P.mouth == null ? 1 : P.mouth; return [dotEye(-.42, -.14, .12), dotEye(.42, -.14, .12), [[-.60, -.52], [-.46, -.62], [-.28, -.58]], [[.28, -.58], [.44, -.63], [.60, -.52]], { blob: [0, .40, .13 + .05 * o, .10 + .13 * o] }]; };
const spiral = (cx, cy, r, ph) => { const a = []; for (let i = 0; i <= 26; i++) { const k = i / 26, t = ph + k * TAU * 2.1; a.push([cx + Math.cos(t) * r * k, cy + Math.sin(t) * r * k]); } return a; };
E.dizzy = P => { const ph = (P.b || 0) * 2.1; return [spiral(-.44, -.16, .29, ph), spiral(.44, -.16, .29, ph + 2), [[-.52, .46], [-.30, .33], [-.08, .48], [.16, .33], [.38, .47], [.54, .36]]]; };
const heart = (cx, cy, r) => { const a = []; for (let i = 0; i < 30; i++) { const t = TAU * i / 30; a.push([cx + r * Math.pow(Math.sin(t), 3), cy - r * (13 * Math.cos(t) - 5 * Math.cos(2 * t) - 2 * Math.cos(3 * t) - Math.cos(4 * t)) / 16]); } return a; };
E.love = () => [{ fill: heart(-.43, -.16, .27), col: '#E0243C' }, { fill: heart(.43, -.16, .27), col: '#E0243C' }, { mouthD: [0, .24, .30, .30] }];
const star = (cx, cy, r, ph) => { const a = []; for (let i = 0; i < 10; i++) { const t = ph + TAU * i / 10, q = i % 2 ? r * .46 : r; a.push([cx + Math.sin(t) * q, cy - Math.cos(t) * q]); } return a; };
E.star = P => [{ fill: star(-.43, -.15, .33, (P.b || 0) * .12) }, { fill: star(.43, -.15, .33, -(P.b || 0) * .12) }, { mouthD: [0, .22, .36, .36] }];
E.cool = () => [{ fill: [[-.84, -.32], [-.08, -.28], [-.10, -.04], [-.22, .10], [-.56, .11], [-.74, -.02]] }, { fill: [[.08, -.28], [.84, -.34], [.74, -.04], [.58, .09], [.24, .10], [.10, -.04]] }, [[-.86, -.30], [.86, -.32]], { line: [[-.62, -.20], [-.50, -.06]], col: '#fff', w: .6 }, { line: [[.32, -.20], [.44, -.06]], col: '#fff', w: .6 }, [[-.24, .42], [.08, .47], [.34, .30]]];
E.tongue = () => [dotEye(-.42, -.12, .10), dotEye(.42, -.12, .10), { fill: [[-.02, .38], [.26, .36], [.27, .58], [.17, .70], [.05, .66], [-.01, .54]], col: '#E0243C' }, [[-.34, .28], [-.16, .40], [.10, .41], [.34, .28]]];
E.grit = () => [[[-.72, -.42], [-.30, -.20]], [[.30, -.20], [.72, -.42]], dotEye(-.42, -.04, .09), dotEye(.42, -.04, .09), [[-.48, .26], [.48, .24], [.50, .58], [-.46, .60], [-.48, .26]], { line: [[-.47, .43], [.49, .41]], w: .55 }, { line: [[-.16, .26], [-.15, .59]], w: .55 }, { line: [[.17, .25], [.18, .58]], w: .55 }];
U.EXP = E;

function drawFace(ctx, P, T, C) {
  const k = clamp(P.face == null ? 1 : P.face, 0, 1.2); if (k < .55 || !P.exp || P.exp === 'blank') return;
  const F = FACE, lx = P.lookX || 0, ly = P.lookY || 0, tilt = P.headTilt || 0, ct = Math.cos(tilt), st = Math.sin(tilt);
  const fl = P.flip ? -1 : 1; // keep faces readable when the whale is mirrored
  const j = (x, y) => [x + .022 * hash(Math.round(x * 97), Math.round(y * 89), T.sd + 5), y + .022 * hash(Math.round(x * 71), Math.round(y * 53), T.sd + 9)];
  const at = (x, y, jit = true) => { if (jit) [x, y] = j(x, y); x = x * fl; const X = x * ct - y * st + lx, Y = x * st + y * ct + ly; return T.xf(T.boil([F.x + X * F.r, F.y + Y * F.r], .5)); };
  const w = .118 * F.r * P.s * (P.lineK || 1) * (P.squeeze || 1), line = C.line || '#1B1618';
  for (const it of E[P.exp](P)) {
    if (Array.isArray(it)) stroke(ctx, it.map(p => at(p[0], p[1])), w, line);
    else if (it.line) stroke(ctx, it.line.map(p => at(p[0], p[1])), w * (it.w || 1), it.col || line);
    else if (it.fill) { poly(ctx, it.fill.map(p => at(p[0], p[1], false))); ctx.fillStyle = it.col || line; ctx.lineJoin = 'round'; ctx.fill(); if (!it.col) { ctx.lineWidth = w * .5; ctx.strokeStyle = line; ctx.stroke(); } }
    else if (it.blob) { const [cx, cy, rx, ry] = it.blob, a = []; for (let i = 0; i < 22; i++) { const t = TAU * i / 22, q = 1 + .10 * noise(i * .6, 3, T.sd); a.push(at(cx + Math.cos(t) * rx * q, cy + Math.sin(t) * ry * q, false)); } poly(ctx, a); ctx.fillStyle = line; ctx.fill(); }
    else if (it.mouthD) { // open smile with tongue
      const [cx, cy, rx, h] = it.mouthD, m = [], tg = [];
      for (let i = 0; i <= 18; i++) { const t = Math.PI * i / 18; m.push(at(cx - Math.cos(t) * rx, cy + Math.pow(Math.sin(t), .75) * h, false)); }
      for (let i = 0; i < 20; i++) { const t = TAU * i / 20; tg.push(at(cx + .04 + Math.cos(t) * rx * .56, cy + h * 1.02 + Math.sin(t) * h * .52, false)); }
      ctx.save(); poly(ctx, m); ctx.fillStyle = line; ctx.fill(); ctx.lineWidth = w * .7; ctx.strokeStyle = line; ctx.lineJoin = 'round'; ctx.stroke();
      if (h > .2) { poly(ctx, m); ctx.clip(); poly(ctx, tg); ctx.fillStyle = '#E0243C'; ctx.fill(); }
      ctx.restore();
    }
  }
}

function drawBand(ctx, P, T) { // sweatband, same stripes as the original, plus two fluttering ends
  const F = FACE, n = 14, fl = P.flip ? -1 : 1, off = P.bandY || 0;
  const at = (u, v) => { const x = u * 1.16, arch = -.90 + .36 * u * u + .05 * u + off; return T.xf(T.boil([F.x + fl * x * F.r, F.y + (arch + v * .40) * F.r], .7)); };
  const strip = (v0, v1, col) => { const a = [], b = []; for (let i = 0; i <= n; i++) { const u = -1 + 2 * i / n; a.push(at(u, v0)); b.unshift(at(u, v1)); } poly(ctx, a.concat(b)); ctx.fillStyle = col; ctx.fill(); };
  const flap = P.ribbon || 0;
  for (const [ang, len] of [[-.55 + flap, .62], [.02 + flap * .7, .56]]) { // knot ends
    const o = [1.13, -.34 + off], q = [], r = []; for (let i = 0; i <= 6; i++) { const k = i / 6, a = ang + Math.sin(k * 3 + flap * 5) * .28, w = .06 + .05 * k; const x = o[0] + Math.cos(a) * len * k, y = o[1] + Math.sin(a) * len * k; q.push([x - Math.sin(a) * w, y + Math.cos(a) * w]); r.unshift([x + Math.sin(a) * w, y - Math.cos(a) * w]); }
    const pt = q.concat(r).map(p => T.xf(T.boil([F.x + fl * p[0] * F.r, F.y + p[1] * F.r], .7)));
    poly(ctx, pt); ctx.fillStyle = '#fff'; ctx.fill(); ctx.lineWidth = .05 * F.r * P.s; ctx.strokeStyle = '#2A3FBE'; ctx.lineJoin = 'round'; ctx.stroke();
  }
  strip(0, 1, '#fff'); strip(0, .22, '#2A3FBE'); strip(.39, .62, '#D81F33'); strip(.79, 1.02, '#2A3FBE');
}

/* C: {ink, paper, line} */
U.drawWhale = (ctx, P, C) => {
  const T = makeXf(P), full = (p, i) => T.xf(T.boil(bend(p, P, i))), still = p => T.xf(T.boil(bend(p, P))), m = clamp(P.face == null ? 1 : P.face, 0, 1.2);
  poly(ctx, G.outer.map(full)); ctx.fillStyle = C.ink; ctx.fill();
  ctx.fillStyle = C.paper;
  if (m < 1e-3) { poly(ctx, G.belly.map(still)); ctx.fill(); }
  else { // belly -> round face; dips in size half-way so it reads as "opening"
    const k = clamp(m), dip = 1 - .55 * Math.sin(Math.PI * k), r = FACE.r * (m > 1 ? m : 1), e = ss(0, 1, k);
    poly(ctx, G.belly.map((p, i) => { const c = G.circ[i], q = [FACE.x + c[0] * r, FACE.y + c[1] * r], x = lerp(p[0], q[0], e), y = lerp(p[1], q[1], e); return T.xf(T.boil([FACE.x + (x - FACE.x) * dip, FACE.y + (y - FACE.y) * dip], 1.25)); })); ctx.fill();
  }
  const e = 1 - ss(0, .35, m);
  if (e > .02) for (const g of [G.patch, G.dot]) { poly(ctx, g.map(p => still([14 + (p[0] - 14) * e, 11.9 + (p[1] - 11.9) * e]))); ctx.fill(); }
  drawFace(ctx, P, T, C);
  if (P.band) drawBand(ctx, P, T);
};
U.bandOnly = (ctx, P) => drawBand(ctx, P, makeXf(P));   // the loose sweatband, for when it flies off
U.blowhole = [6.6, 4.35];

/* ---------- water ---------- */
U.drop = (ctx, x, y, r, a, col = '#7FD0F5', hi = '#fff') => { // teardrop flying along angle a: round nose, tapered tail, one glint
  ctx.save(); ctx.translate(x, y); ctx.rotate(a);
  ctx.beginPath(); ctx.moveTo(-r * 1.35, -r * .05); ctx.bezierCurveTo(-r * .5, -r * .16, -r * .28, -r * .72, r * .28, -r * .66); ctx.bezierCurveTo(r * 1.08, -r * .60, r * 1.06, r * .66, r * .24, r * .64); ctx.bezierCurveTo(-r * .30, r * .66, -r * .5, r * .12, -r * 1.35, -r * .05); ctx.closePath(); ctx.fillStyle = col; ctx.fill();
  if (hi && r > 7) { ctx.strokeStyle = hi; ctx.lineWidth = r * .17; ctx.lineCap = 'round'; ctx.beginPath(); ctx.arc(r * .26, 0, r * .36, -2.5, -1.25); ctx.stroke(); }
  ctx.restore();
};
/* spout from the blowhole. k 0..1 life, sc px per unit, ang rotation of the whale, b drawing index */
const CURL = [[.10, .5], [.14, -.9], [.38, -2.3], [1.05, -3.5], [2.15, -3.95], [3.05, -3.35], [3.05, -2.35], [2.30, -2.0], [1.85, -2.55]];
const STEM = [[0, .5], [-.03, -1.0], [.05, -2.4], [-.03, -3.7], [.02, -4.9]];
const along = (pts, t) => { const n = pts.length - 1, u = clamp(t) * n, i = Math.min(n - 1, Math.floor(u)), f = u - i, p = k => pts[clamp(k, 0, n)], a = p(i - 1), b = p(i), c = p(i + 1), d = p(i + 2), q = j => .5 * (2 * b[j] + (c[j] - a[j]) * f + (2 * a[j] - 5 * b[j] + 4 * c[j] - d[j]) * f * f + (3 * b[j] - a[j] - 3 * c[j] + d[j]) * f * f * f); return [q(0), q(1)]; };
U.spout = (ctx, o, ang, sc, k, b, seed, col = '#7FD0F5', hi = '#fff') => { // shoots up, holds, then the pressure drops and it sinks back while the drops fall
  if (k <= 0 || k >= 1) return;
  const ca = Math.cos(ang), sa = Math.sin(ang), at = (x, y) => [o[0] + sc * (x * ca - y * sa), o[1] + sc * (x * sa + y * ca)];
  const up = 1 - Math.pow(1 - clamp(k / .26), 2.4), fall = ss(.50, .80, k), end = up * (1 - .62 * fall), z = (1 - .72 * fall) * (1 + .10 * Math.sin(clamp(k / .5) * 9) * Math.exp(-k * 6));
  const jet = (pts, m, h, w, e = 1) => { const a = [], n = 26; for (let i = 0; i <= n; i++) { const [x, y] = along(pts, end * e * i / n); a.push(at(z * m * x + .07 * noise(i * .5, b, seed), z * h * (y - .5) + .5 + .07 * noise(i * .5, b + 9, seed))); } stroke(ctx, a, w * sc * (1 - .25 * fall), col); };
  const h = 1 + .06 * hash(b, 1, seed);
  if (fall < .97) { jet(CURL, -1, h, .62); jet(CURL, 1.04, h * .96, .62); jet(STEM, 1, h, .70, .94); }
  const r = rng(seed * 7 + 3);
  [[-2.7, -4.0, -6.6, -5.2], [0, -5.0, -.7, -7.4], [2.7, -4.0, 6.4, -5.8], [1.3, -4.4, 3.1, -7.2], [-1.2, -4.4, -3.2, -7.8], [-3.1, -3.0, -4.4, -2.4], [3.1, -3.0, 4.3, -2.2]].forEach(([x0, y0, vx0, vy0], n) => { // drops leave the curls one after another and fall in arcs
    const vx = vx0 + (r() - .5) * 1.2, vy = vy0 + (r() - .5) * 1.4, t0 = .17 + n * .035 + r() * .03, sz = .56 + r() * .34, u = (k - t0) / .68; if (u <= 0 || u >= 1) return;
    const p = at(x0 + vx * u, y0 + vy * u + 13 * u * u), g = ss(0, .12, u) * (1 - ss(.78, 1, u));
    if (g > .05) U.drop(ctx, p[0], p[1], sz * sc * g, Math.atan2(vy + 26 * u, vx) + ang, col, hi);
  });
};
})();
