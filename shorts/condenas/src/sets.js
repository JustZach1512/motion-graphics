// Sets for "La baraja imposible": the casino, Doña Sentencia's court and Marta's cell.
import { THREE, toon, basic, G3, G5, GH, mesh, group, sphere, box, cyl, D2R, ctex, hash } from '../../engine/engine.js';
import * as T from '../../engine/textures.js';
import * as EP from '../../engine/props.js';
import * as P from './props.js';

function room(bg, hemi = ['#fff0dc', '#4a3020', .8]) {
  const s = new THREE.Scene(); s.background = new THREE.Color(bg);
  s.add(new THREE.HemisphereLight(...hemi));
  const key = new THREE.DirectionalLight('#fff0d8', 1.3); key.position.set(-6, 9, 8); key.castShadow = true; key.shadow.mapSize.set(2048, 2048);
  Object.assign(key.shadow.camera, { left: -9, right: 9, top: 9, bottom: -9 }); key.shadow.bias = -.0004; s.add(key);
  return { s, key };
}

export async function casino() {
  const { s } = room('#2a0e10', ['#ffe0c0', '#3a1010', .75]);
  const carpet = ctex(256, 256, (x) => { x.fillStyle = '#6a1420'; x.fillRect(0, 0, 256, 256); for (let i = 0; i < 40; i++) { x.fillStyle = i % 2 ? '#c9a14a' : '#2a3a6a'; x.beginPath(); x.arc(hash(i) * 256, hash(i + 9) * 256, 6 + hash(i + 3) * 10, 0, 7); x.fill(); } }, { repeat: [8, 8] });
  mesh(new THREE.PlaneGeometry(30, 24), toon('#ffffff', { map: carpet, outline: false }), { r: [-90, 0, 0], p: [0, 0, 0], parent: s });
  mesh(new THREE.PlaneGeometry(30, 10), toon('#ffffff', { map: T.wallpaper('#5a1420', '#6e1a28', { repeat: [8, 2], motif: '#c9a14a' }), outline: false }), { p: [0, 5, -6], parent: s });
  mesh(box(30, 1.2, .2), toon('#3a1a10', { g: G3 }), { p: [0, .6, -5.9], parent: s });
  const table = P.casinoTable(s, [0, 0, 0]); table.rotation.y = Math.PI;   // round side towards the camera, dealer behind
  [-6.5, -4.6, 4.6, 6.5].forEach((x, i) => P.slotMachine(s, [x, 0, -4.8], 0, ['#c0392b', '#2f5d8a', '#2f8a5a', '#c9a14a'][i]));
  const sign = T.textBoard('CASINO', { w: 640, h: 160, font: '110px Rye', bg: '#1c0a0c', color: '#ffd23a', border: '#ffd23a' });
  mesh(new THREE.PlaneGeometry(4, 1), toon('#ffffff', { map: sign, emissive: '#ffd23a', ei: .25, emissiveMap: sign, outline: false }), { p: [0, 6.6, -5.88], parent: s });
  EP.hangingLamp(s, [0, 5.4, .4], { cord: 3, color: '#1f6b45', intensity: 16 });
  const dk = P.deck(s, [1.6, 1.5, -.2], 52, 20);
  const shuf = P.shuffle(s);
  return { scene: s, table, deck: dk, shuffle: shuf };
}

export async function court() {
  const { s } = room('#3a2414');
  const floor = ctex(256, 256, (x) => { for (let i = 0; i < 8; i++) for (let j = 0; j < 8; j++) { x.fillStyle = (i + j) % 2 ? '#2a2a2a' : '#e8e0cc'; x.fillRect(i * 32, j * 32, 32, 32); } }, { repeat: [6, 5] });
  mesh(new THREE.PlaneGeometry(28, 22), toon('#ffffff', { map: floor, outline: false }), { r: [-90, 0, 0], parent: s });
  mesh(new THREE.PlaneGeometry(28, 12), toon('#ffffff', { map: T.panels('#7a4a2a'), outline: false }), { p: [0, 6, -6], parent: s });
  mesh(new THREE.PlaneGeometry(28, 12), toon('#ffffff', { map: T.panels('#7a4a2a'), outline: false }), { p: [-9, 6, 4], r: [0, 90, 0], parent: s });
  for (let i = 0; i < 4; i++) mesh(cyl(.35, .4, 9, 20), toon('#e8dcc0', { g: G5, ol: .004 }), { p: [-7.5 + i * 5, 4.5, -5.6], parent: s });
  P.seal(s, [0, 6.6, -5.9]);
  const b = P.bench(s, [0, 0, -3.6], 'DOÑA SENTENCIA');
  const hg = P.hourglass(s, [1.7, 2.94, -3.5], .55);
  P.lectern(s, [-2.6, 0, 1.6], 10); P.lectern(s, [2.6, 0, 1.6], -10);
  const clockT = ctex(128, 128, (x) => { x.fillStyle = '#fbf6e8'; x.beginPath(); x.arc(64, 64, 62, 0, 7); x.fill(); x.strokeStyle = '#1c1a18'; x.lineWidth = 6; x.stroke(); x.beginPath(); x.moveTo(64, 64); x.lineTo(64, 22); x.moveTo(64, 64); x.lineTo(92, 72); x.stroke(); });
  mesh(cyl(.7, .7, .1, 32), [toon('#5a2e16'), toon('#ffffff', { map: clockT, g: GH, outline: false }), toon('#5a2e16')], { p: [-5.2, 7.2, -5.9], r: [90, 0, 0], parent: s });
  return { scene: s, hourglass: hg };
}

export async function cell() {
  const { s, key } = room('#2a2e36', ['#e8eef8', '#30343c', .85]);
  key.position.set(4, 9, 6);
  mesh(new THREE.PlaneGeometry(20, 16), toon('#7a7e86', { outline: false }), { r: [-90, 0, 0], p: [0, 0, 0], parent: s });
  const brick = T.brick('#8a8e96', { repeat: [3, 2] });
  mesh(new THREE.PlaneGeometry(9, 7), toon('#ffffff', { map: brick, outline: false }), { p: [0, 3.5, -3], parent: s });
  mesh(new THREE.PlaneGeometry(9, 7), toon('#ffffff', { map: brick, outline: false }), { p: [-4.5, 3.5, 1.5], r: [0, 90, 0], parent: s });
  mesh(new THREE.PlaneGeometry(9, 7), toon('#ffffff', { map: brick, outline: false }), { p: [4.5, 3.5, 1.5], r: [0, -90, 0], parent: s });
  mesh(new THREE.PlaneGeometry(9, 9), toon('#6a6e76', { outline: false, side: THREE.DoubleSide }), { p: [0, 7, 1.5], r: [90, 0, 0], parent: s });
  // barred window with daylight
  mesh(new THREE.PlaneGeometry(1.6, 1.1), basic({ color: '#cfe8ff' }), { p: [1.8, 5.2, -2.98], parent: s, cast: false });
  for (let i = 0; i < 4; i++) mesh(cyl(.035, .035, 1.1, 6), toon('#4a5058', { g: G3 }), { p: [1.2 + i * .4, 5.2, -2.95], parent: s });
  const tally = mesh(new THREE.PlaneGeometry(4, 2), toon('#ffffff', { map: P.tallyWall(), transparent: true, outline: false, depthWrite: false }), { p: [-1.6, 4.3, -2.97], parent: s, cast: false });
  P.cot(s, [-3.4, 0, -1], 0);
  P.cellTable(s, [.6, 0, -1.2]);
  const piles = P.deckPiles(s, [[-.1, -1.5, 3, 10], [1.3, -1.4, 2, -15], [3.3, -2.3, 8, 5], [3.9, -1.3, 10, -8], [-2.2, -2.4, 9, 20], [3.6, .4, 7, 30], [-1.6, 1.2, 6, -25], [2.5, 1.4, 5, 12], [-3.6, 1.6, 9, 0], [1.2, -2.5, 11, 18]].map(([x, z, h, r]) => [x, z, h, r]));
  piles.root.position.y = 0;
  const dk = P.deck(s, [.6, 1.55, -1.2], 52, 0);
  const shuf = P.shuffle(s);
  const front = P.bars(s, [0, 0, 4.2], 9, 7);
  const day = T.textBoard('DÍA 1', { w: 420, h: 140, font: 'bold 92px Georgia', bg: '#c9a14a', color: '#2a1a0a', border: '#5a2e16' });
  const signMat = toon('#ffffff', { map: day, g: GH, ol: .004 });
  const sign = mesh(box(1.9, .64, .06), signMat, { p: [-2.2, 5.6, -2.9], parent: s });
  const signs = {};
  const setSign = (txt) => { if (!signs[txt]) signs[txt] = T.textBoard(txt, { w: 420, h: 140, font: 'bold 84px Georgia', bg: '#c9a14a', color: '#2a1a0a', border: '#5a2e16' }); if (signMat.map !== signs[txt]) { signMat.map = signs[txt]; signMat.needsUpdate = true; } };
  signs['DÍA 1'] = day;
  EP.hangingLamp(s, [.6, 6.9, -1.2], { cord: .1, color: '#4a5058', intensity: 10 });
  return { scene: s, piles, deck: dk, shuffle: shuf, bars: front, setSign, tally };
}
