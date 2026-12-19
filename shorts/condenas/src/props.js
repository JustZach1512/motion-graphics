// Props for "La baraja imposible": playing cards, the shuffle, casino table, judge's bench, hourglass, cell bits.
import { THREE, toon, basic, G3, G5, GH, mesh, group, sphere, box, cyl, D2R, ctex, hash, clamp, lerp, E, INK } from '../../engine/engine.js';
import * as T from '../../engine/textures.js';

const M = {}; const mat = (k, f) => M[k] || (M[k] = f());
const CW = .42, CH = .6, CT = .012;      // card width, height, thickness (world units)

// ---------- cards ----------
const SUITS = [['♠', '#1c1a22'], ['♥', '#c0392b'], ['♦', '#c0392b'], ['♣', '#1c1a22']];
const RANKS = ['A', '2', '3', '4', '5', '6', '7', '8', '9', '10', 'J', 'Q', 'K'];
const faceTex = {};
function cardFace(i) {
  if (faceTex[i]) return faceTex[i];
  const [s, col] = SUITS[Math.floor(i / 13) % 4], r = RANKS[i % 13];
  return faceTex[i] = ctex(140, 200, (x) => {
    x.fillStyle = '#fbf8f0'; x.beginPath(); x.roundRect(0, 0, 140, 200, 14); x.fill();
    x.fillStyle = col; x.font = 'bold 34px Georgia'; x.textAlign = 'left'; x.fillText(r, 10, 38); x.font = '30px Georgia'; x.fillText(s, 12, 70);
    x.textAlign = 'center'; x.font = '84px Georgia'; x.fillText(s, 70, 132);
  });
}
const backTex = () => mat('backT', () => ctex(140, 200, (x) => {
  x.fillStyle = '#fbf8f0'; x.beginPath(); x.roundRect(0, 0, 140, 200, 14); x.fill();
  x.fillStyle = '#b3262b'; x.beginPath(); x.roundRect(9, 9, 122, 182, 9); x.fill();
  x.strokeStyle = '#f2c6c0'; x.lineWidth = 2; for (let k = -200; k < 200; k += 14) { x.beginPath(); x.moveTo(9 + k, 9); x.lineTo(9 + k + 182, 191); x.stroke(); x.beginPath(); x.moveTo(131 - k, 9); x.lineTo(131 - k - 182, 191); x.stroke(); }
}));
// one card lying flat (face up = +y), origin at its centre
export function card(i = 0) {
  const g = new THREE.Group();
  const edge = mat('cedge', () => toon('#f4efe2', { g: G3, outline: false }));
  const face = mat('cface' + i, () => toon('#ffffff', { map: cardFace(i), g: GH, outline: false }));
  const back = mat('cback', () => toon('#ffffff', { map: backTex(), g: GH, outline: false }));
  mesh(box(CW, CT, CH), [edge, edge, face, back, edge, edge], { parent: g, cast: false });
  return g;
}
// a squared deck (face down), origin at the bottom centre
export function deck(parent, p, n = 52, ry = 0) {
  const g = group(parent, p, [0, ry, 0]);
  const side = mat('dside', () => toon('#efe8d8', { g: G3, ol: .003 }));
  const back = mat('cback', () => toon('#ffffff', { map: backTex(), g: GH, outline: false }));
  mesh(box(CW, n * CT * .6, CH), [side, side, back, side, side, side], { p: [0, n * CT * .3, 0], parent: g });
  return g;
}
// piles of finished decks everywhere in the cell; set(n) shows the first n
export function deckPiles(parent, spots) {
  const g = group(parent); const items = [];
  spots.forEach(([x, z, h, ry], i) => { for (let k = 0; k < h; k++) { const d = deck(g, [x + (hash(i * 9 + k) - .5) * .06, k * .32, z + (hash(i * 7 + k) - .5) * .06], 52, ry + (hash(i + k * 3) - .5) * 25); items.push(d); } });
  return { root: g, set(n) { items.forEach((d, i) => { d.visible = i < n; }); }, count: items.length };
}

// the riffle shuffle, held between two hands: a left half, a right half and cards flying between them.
// set({ t, mode: 'riffle' | 'fake' | 'still', hold: [leftWorld, rightWorld] }) - the halves follow the hands
export function shuffle(parent) {
  const g = group(parent); const N = 12;
  const left = deck(g, [0, 0, 0], 26), right = deck(g, [0, 0, 0], 26);
  const fly = Array.from({ length: N }, (_, i) => { const c = card(i * 4 + 1); g.add(c); return c; });
  return {
    root: g, left, right,
    set({ t, mode = 'riffle', a, b }) {
      left.position.copy(a); right.position.copy(b);
      left.rotation.set(0, 0, mode === 'still' ? 0 : -.35 - .1 * Math.sin(t * 9)); right.rotation.set(0, 0, mode === 'still' ? 0 : .35 + .1 * Math.sin(t * 9));
      fly.forEach((c, i) => {
        const ph = ((t * 2.2 + i / N) % 1); c.visible = mode !== 'still';
        // riffle: cards arc from both halves into the middle; fake: they just hop up and land back in place
        const from = i % 2 ? a : b, mid = a.clone().lerp(b, .5);
        if (mode === 'riffle') { c.position.copy(from).lerp(mid, ph); c.position.y += .15 + Math.sin(ph * Math.PI) * .35; c.rotation.set(0, 0, (i % 2 ? -1 : 1) * (1 - ph) * .6); }
        else { c.position.copy(from); c.position.y += .12 + Math.sin(ph * Math.PI) * .45; c.rotation.set(Math.sin(ph * Math.PI) * .9, 0, 0); }
      });
    },
  };
}

// ---------- casino ----------
export function casinoTable(parent, p) {
  const g = group(parent, p);
  const felt = ctex(512, 256, (x) => { x.fillStyle = '#1f6b45'; x.fillRect(0, 0, 512, 256); x.strokeStyle = '#e8d9a8'; x.lineWidth = 4; x.beginPath(); x.ellipse(256, 150, 180, 70, 0, Math.PI, 0); x.stroke();
    for (let i = 0; i < 5; i++) { x.strokeRect(80 + i * 76, 170, 50, 66); } x.fillStyle = '#e8d9a8'; x.font = '26px Rye'; x.textAlign = 'center'; x.fillText('BLACKJACK PAGA 3 A 2', 256, 120); });
  const sh = new THREE.Shape(); sh.moveTo(-2.6, -1); sh.lineTo(2.6, -1); sh.quadraticCurveTo(2.6, 1.6, 0, 1.6); sh.quadraticCurveTo(-2.6, 1.6, -2.6, -1);
  const top = new THREE.ShapeGeometry(sh, 24); top.rotateX(-Math.PI / 2);
  const uv = top.attributes.uv; for (let i = 0; i < uv.count; i++) uv.setXY(i, (uv.getX(i) + 2.6) / 5.2, 1 - (uv.getY(i) + 1) / 2.6);
  mesh(top, toon('#ffffff', { map: felt, g: G5, outline: false }), { p: [0, 1.5, 0], parent: g });
  const rim = new THREE.ExtrudeGeometry(sh, { depth: .18, bevelEnabled: true, bevelThickness: .06, bevelSize: .08, bevelSegments: 3 }); rim.rotateX(-Math.PI / 2);
  mesh(rim, toon('#5a2e16', { g: G3, ol: .004 }), { p: [0, 1.32, 0], s: [1.02, 1, 1.02], parent: g });
  mesh(box(4.6, 1.3, 2), toon('#3a1e10', { g: G3 }), { p: [0, .66, .2], parent: g });
  // chip stacks
  [['#c0392b', -1.6, .9], ['#2f5d8a', -1.1, 1.1], ['#1c1a22', 1.2, 1.0], ['#e8b13c', 1.7, .8]].forEach(([c, x, z], i) => { for (let k = 0; k < 3 + i; k++) mesh(cyl(.14, .14, .05, 18), mat('chip' + c, () => toon(c, { g: G3, ol: .003 })), { p: [x, 1.55 + k * .05, z], parent: g }); });
  return g;
}
export function slotMachine(parent, p, ry = 0, col = '#c0392b') {
  const g = group(parent, p, [0, ry, 0]);
  mesh(box(1.2, 2.6, 1), toon(col, { g: G3, ol: .004 }), { p: [0, 1.3, 0], parent: g });
  const scr = ctex(256, 128, (x) => { x.fillStyle = '#fff6d6'; x.fillRect(0, 0, 256, 128); x.font = '70px Georgia'; x.textAlign = 'center'; ['7', '🍒', '7'].forEach((s, i) => { x.fillStyle = '#c0392b'; x.fillText(s, 45 + i * 83, 92); }); });
  mesh(new THREE.PlaneGeometry(.9, .45), toon('#ffffff', { map: scr, emissive: '#fff0c0', ei: .5, emissiveMap: scr, outline: false }), { p: [0, 1.7, .51], parent: g });
  mesh(cyl(.04, .04, .7, 8), mat('lever', () => toon('#c9c9c9', { g: G3 })), { p: [.68, 1.7, 0], parent: g });
  mesh(sphere(.11, 12, 8), mat('knob', () => toon('#c0392b', { g: G3 })), { p: [.68, 2.08, 0], parent: g });
  return g;
}

// ---------- court ----------
export function bench(parent, p, name) {
  const g = group(parent, p);
  const wood = mat('benchW', () => toon('#ffffff', { map: T.wood('#7a4424', { plank: 128 }), g: G5 }));
  mesh(box(5.2, 2.8, 1.6), wood, { p: [0, 1.4, 0], parent: g });
  mesh(box(5.5, .14, 1.9), toon('#4a2814', { g: G3 }), { p: [0, 2.87, 0], parent: g });
  for (let i = 0; i < 4; i++) mesh(box(1.0, 1.9, .05), toon('#6a3a1e', { g: G3, ol: .003 }), { p: [-1.8 + i * 1.2, 1.3, .82], parent: g });
  const plate = T.textBoard(name, { w: 640, h: 110, font: 'bold 64px Georgia', bg: '#d8a640', color: '#2a1a0a' });
  mesh(new THREE.PlaneGeometry(2.4, .42), toon('#ffffff', { map: plate, g: GH, outline: false }), { p: [0, 2.45, .84], parent: g });
  return g;
}
export function hourglass(parent, p, s = 1) {
  const g = group(parent, p); g.scale.setScalar(s);
  const fr = mat('hgF', () => toon('#5a2e16', { g: G3, ol: .004 }));
  mesh(cyl(.4, .4, .08, 20), fr, { p: [0, 0, 0], parent: g }); mesh(cyl(.4, .4, .08, 20), fr, { p: [0, 1.2, 0], parent: g });
  [[-.32, -.32], [.32, .32], [-.32, .32], [.32, -.32]].forEach(([x, z]) => mesh(cyl(.035, .035, 1.2, 6), fr, { p: [x, .6, z], parent: g }));
  const gl = new THREE.LatheGeometry([[.02, 0], [.3, .05], [.3, .3], [.05, .58], [.05, .62], [.3, .9], [.3, 1.15], [.02, 1.2]].map(([a, b]) => new THREE.Vector2(a, b)), 20);
  mesh(gl, toon('#d8ecf0', { g: GH, transparent: true, opacity: .4, depthWrite: false, ol: .003 }), { parent: g, cast: false });
  const sandTop = mesh(new THREE.ConeGeometry(.26, .3, 18), toon('#e8c070', { g: G3, outline: false }), { p: [0, .78, 0], r: [180, 0, 0], parent: g });
  const sandBot = mesh(new THREE.ConeGeometry(.28, .3, 18), toon('#e8c070', { g: G3, outline: false }), { p: [0, .2, 0], parent: g });
  return { root: g, set(v) { sandTop.scale.setScalar(Math.max(.05, 1 - v)); sandBot.scale.setScalar(Math.max(.05, v)); } };
}
export function lectern(parent, p, ry = 0) {
  const g = group(parent, p, [0, ry, 0]);
  mesh(box(1.6, 1.7, .9), mat('lect', () => toon('#ffffff', { map: T.wood('#8a5030', { plank: 96 }), g: G5 })), { p: [0, .85, 0], parent: g });
  mesh(box(1.8, .1, 1.1), toon('#4a2814', { g: G3 }), { p: [0, 1.74, 0], r: [-8, 0, 0], parent: g });
  return g;
}
export function seal(parent, p) {   // round wall emblem: scales of justice and a deck of cards
  const t = ctex(256, 256, (x) => {
    x.fillStyle = '#d8a640'; x.beginPath(); x.arc(128, 128, 124, 0, 7); x.fill(); x.fillStyle = '#7a4424'; x.beginPath(); x.arc(128, 128, 104, 0, 7); x.fill();
    x.strokeStyle = '#f2e3c0'; x.lineWidth = 8; x.beginPath(); x.moveTo(128, 60); x.lineTo(128, 190); x.moveTo(60, 90); x.lineTo(196, 90); x.moveTo(90, 190); x.lineTo(166, 190); x.stroke();
    [[70, 90], [186, 90]].forEach(([cx]) => { x.beginPath(); x.moveTo(cx, 90); x.lineTo(cx - 24, 140); x.lineTo(cx + 24, 140); x.closePath(); x.stroke(); x.beginPath(); x.arc(cx, 140, 24, 0, Math.PI); x.stroke(); });
  });
  return mesh(cyl(1.1, 1.1, .1, 40), [toon('#d8a640', { g: G3 }), toon('#ffffff', { map: t, g: GH, outline: false }), toon('#d8a640')], { p, r: [90, 0, 0], parent });
}
export function paper(text) {   // a sheet held in a hand
  const g = new THREE.Group();
  const t = ctex(256, 340, (x) => { x.fillStyle = '#f6f1e4'; x.fillRect(0, 0, 256, 340); x.fillStyle = '#1c1a18'; x.font = 'bold 30px Georgia'; x.textAlign = 'center'; text.split('\n').forEach((l, i) => x.fillText(l, 128, 60 + i * 38));
    for (let r = 0; r < 7; r++) x.fillRect(30, 150 + r * 22, 196 - (r % 3) * 30, 6); x.fillStyle = '#2f9e44'; x.font = 'bold 54px Georgia'; x.fillText('✔', 190, 320); });
  mesh(box(.75, 1.0, .02), toon('#ffffff', { map: t, side: THREE.DoubleSide, ol: .003 }), { parent: g });
  return g;
}
export function briefcase() {
  const g = new THREE.Group(); const b = mat('bc', () => toon('#5a2e16', { g: G3, ol: .004 }));
  mesh(box(.9, .65, .22), b, { p: [0, -.4, 0], parent: g }); mesh(new THREE.TorusGeometry(.14, .03, 6, 12, Math.PI), b, { p: [0, -.07, 0], parent: g });
  return g;
}

// ---------- cell ----------
export function bars(parent, p, w = 6, h = 5, open = 0) {
  const g = group(parent, p); const m = mat('bars', () => toon('#5a6068', { g: G3, ol: .003 }));
  const door = group(g, [-1.1, 0, 0]);
  for (let x = -w / 2; x <= w / 2 + 1e-6; x += .42) { const inDoor = x > -1.1 && x < 1.1; mesh(cyl(.045, .045, h, 8), m, { p: [inDoor ? x + 1.1 : x, h / 2, 0], parent: inDoor ? door : g }); }
  [0.2, h - .2].forEach(y => { mesh(box(w / 2 - 1.1, .12, .12), m, { p: [-(w / 2 + 1.1) / 2, y, 0], parent: g }); mesh(box(w / 2 - 1.1, .12, .12), m, { p: [(w / 2 + 1.1) / 2, y, 0], parent: g }); mesh(box(2.2, .12, .12), m, { p: [1.1, y, 0], parent: door }); });
  return { root: g, setOpen(v) { door.rotation.y = -v * 1.7; } };
}
export function cot(parent, p, ry = 0) {
  const g = group(parent, p, [0, ry, 0]);
  mesh(box(1.4, .5, 3.2), toon('#6a7078', { g: G3, ol: .003 }), { p: [0, .55, 0], parent: g });
  mesh(box(1.3, .22, 3.0), toon('#d8d2c4', { g: G5 }), { p: [0, .9, 0], parent: g });
  mesh(box(.9, .2, .5), toon('#f4f0e6', { g: G5 }), { p: [0, 1.08, -1.1], parent: g });
  return g;
}
export function cellTable(parent, p) {
  const g = group(parent, p); const m = mat('ctab', () => toon('#8a6a4a', { g: G3, ol: .004 }));
  mesh(box(2.2, .1, 1.3), m, { p: [0, 1.5, 0], parent: g });
  [[-1, -.55], [1, -.55], [-1, .55], [1, .55]].forEach(([x, z]) => mesh(box(.08, 1.5, .08), m, { p: [x, .75, z], parent: g }));
  return g;
}
export function tallyWall(w = 1024, h = 512, n = 400) {   // chalk tally marks, in fives
  return ctex(w, h, (x) => {
    x.fillStyle = 'rgba(0,0,0,0)'; x.clearRect(0, 0, w, h); x.strokeStyle = 'rgba(245,240,230,.85)'; x.lineWidth = 4; x.lineCap = 'round';
    for (let i = 0; i < n; i++) { const gIdx = Math.floor(i / 5), k = i % 5, col = gIdx % 18, row = Math.floor(gIdx / 18), x0 = 20 + col * 55, y0 = 20 + row * 60;
      x.beginPath(); if (k < 4) { x.moveTo(x0 + k * 10, y0); x.lineTo(x0 + k * 10 + (hash(i) - .5) * 3, y0 + 44); } else { x.moveTo(x0 - 6, y0 + 36); x.lineTo(x0 + 38, y0 + 8); } x.stroke(); }
  });
}
