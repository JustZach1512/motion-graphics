// Shot list for "La baraja imposible". Every shot starts on a word of the narration.
import { THREE, k, seg, E, pop, clamp, lerp, hash, D2R, INK } from '../../engine/engine.js';

const TL = window.TIMINGS;
const LN = id => TL.lines.find(l => l.id === id);
const Ls = id => LN(id).start, Le = id => LN(id).end;
const norm = s => s.toLowerCase().normalize('NFD').replace(/[\u0300-\u036f]/g, '').replace(/[^a-z0-9]/g, '');
function Wt(id, word, n = 0, end = false) {
  const ws = LN(id).words.filter(w => norm(w.w).startsWith(norm(word)));
  if (!ws.length) throw new Error(`"${word}" not in ${id}`);
  const w = ws[Math.min(n, ws.length - 1)]; return end ? w.end : w.start;
}
const V = (x, y, z) => new THREE.Vector3(x, y, z);
const title = (lt, a, b, y = 430) => { const st = clamp(lt / .25), sc = lerp(1.7, 1, E.out5(st)); return `<g opacity="${st.toFixed(2)}" transform="translate(540 ${y}) scale(${sc.toFixed(3)})">
  <text text-anchor="middle" font-family="Alfa Slab One" font-size="112" fill="#fff4dc" stroke="${INK}" stroke-width="14" paint-order="stroke">${a}</text>
  <text y="92" text-anchor="middle" font-family="Montserrat" font-weight="900" font-size="58" fill="#ffd23a" stroke="${INK}" stroke-width="10" paint-order="stroke" letter-spacing="3">${b}</text></g>`; };
const stamp = (t, t0, text, y = 760, col = '#d63031') => { const p = pop(t, t0, .3); if (p <= 0) return ''; const sc = lerp(2.4, 1, clamp(p)); return `<g transform="translate(540 ${y}) rotate(-8) scale(${sc.toFixed(3)})" opacity="${clamp((t - t0) / .12).toFixed(2)}">
  <rect x="-430" y="-92" width="860" height="150" rx="18" fill="none" stroke="${col}" stroke-width="16"/><text y="22" text-anchor="middle" font-family="Alfa Slab One" font-size="98" fill="${col}">${text}</text></g>`; };
// chalkboard card for the maths (full screen, like a blackboard)
const board = (inner) => `<rect width="1080" height="1920" fill="#23412f"/><rect x="40" y="200" width="1000" height="1360" rx="20" fill="none" stroke="#8a5a2e" stroke-width="26"/>
  <g font-family="Special Elite" fill="#f4f1e6" text-anchor="middle">${inner}</g>`;
const appear = (t, t0) => clamp((t - t0) / .25);
const N52 = '80.658.175.170.943.878.571.660.636.856.403.766.975.289.505.440.883.277.824.000.000.000.000';

export function makeShots(W) {
  const { sets, chars, talking } = W;
  const { M, MP, MA, J, PIO, G, X1, X2 } = chars;
  const CAS = sets.casino, COURT = sets.court, CELL = sets.cell;
  const S = [];
  const shot = (at, set, cast, pose, cam, fx, extra = {}) => S.push({ at, set, cast, pose, cam, fx: fx || (() => ({})), ...extra });
  const mouth = (who, t, rest = 'smile') => talking(who, t) ? 'talk' : rest;

  // Marta shuffling at a table: hands hold the two halves; x,z of the table centre, y of the table top
  const shuffleAt = (c, SH, t, x, z, y, mode, o = {}) => {
    const a = V(x - .34, y + .22, z), b = V(x + .34, y + .22, z);
    SH.set({ t, mode, a, b }); SH.root.visible = true;
    c.set({ t, pose: 'idle', ikR: a.clone().add(V(-.12, .12, 0)), ikL: b.clone().add(V(.12, .12, 0)), ...o });
  };
  const hideShuf = () => { CAS.shuffle.root.visible = false; CELL.shuffle.root.visible = false; };

  // 1. hook: years of shuffling in a cell full of decks
  shot(0, 'cell', ['MP'], (t, lt) => {
      CELL.piles.set(999); CELL.setSign('AÑO 6.000'); CELL.bars.setOpen(0); CELL.deck.visible = false;
      shuffleAt(MP, CELL.shuffle, t, .6, -1.05, 1.55, 'riffle', { x: .6, z: -2.0, ry: 0, eyes: 'dot', brows: 'worried', mouth: 'flat', look: [0, -.4] }); },
    (t, lt) => ({ pos: [k(lt, [[0, 1.8], [4.4, .9]]), k(lt, [[0, 4.4], [4.4, 3.4]]), k(lt, [[0, 9.5], [4.4, 6.0]])], look: [.4, 2.3, -1.4], fov: 38 }),
    () => ({ dof: { focus: 7.5, aperture: .0009, maxblur: .006 } }), { sfx: [{ t: .3, type: 'riser' }] });
  // 2. "it looks easy. It's impossible."
  shot(Ls('hook2'), 'cell', ['MP'], (t, lt) => {
      CELL.piles.set(999); CELL.setSign('AÑO 6.000'); CELL.deck.visible = false; const imp = t > Wt('hook2', 'imposible') - .1;
      shuffleAt(MP, CELL.shuffle, t, .6, -1.05, 1.55, 'riffle', { x: .6, z: -2.0, ry: 0, eyes: imp ? 'wide' : 'dot', brows: imp ? 'up' : 'worried', mouth: imp ? 'wavy' : 'flat', sweat: imp, look: imp ? [0, .1] : [0, -.4] }); },
    (t, lt) => ({ pos: [.6, 3.1, 3.4 - lt * .4], look: [.6, 2.7, -2], fov: 32 }),
    () => ({ dof: { focus: 5.2, aperture: .0016, maxblur: .008 } }), { sfx: [{ t: Wt('hook2', 'imposible'), type: 'hit' }] });
  // 3. she was a croupier who cheated: fake shuffles
  const tFake = Wt('why', 'fingia') - .1;
  shot(Ls('why'), 'casino', ['M', 'X1', 'X2'], (t, lt) => {
      const fake = t > tFake; CAS.deck.visible = false;
      shuffleAt(M, CAS.shuffle, t, 0, -.75, 1.5, fake ? 'fake' : 'riffle', { x: 0, z: -1.9, ry: 0, eyes: fake ? 'smug' : 'happy', brows: fake ? 'raise' : '', mouth: fake ? 'smirk' : 'smile', look: fake ? [.5, 0] : [0, -.3], blink: fake && Math.sin(t * 2) > .95 });
      X1.set({ t, x: -2.0, z: 2.0, ry: 150, eyes: 'dot', mouth: 'flat', pose: 'idle' }); X2.set({ t, x: 2.0, z: 2.0, ry: -150, eyes: 'dot', mouth: 'smile', pose: 'idle' }); },
    (t, lt) => fake(t) ? { pos: [.4, 3.0, 3.6], look: [0, 2.3, -1.2], fov: 32 } : { pos: [k(lt, [[0, -1.2], [2.6, 0]]), 3.8, 8.6], look: [0, 2.2, -.8], fov: 36 },
    () => ({ dof: { focus: 6, aperture: .001, maxblur: .006 } }), { sfx: [{ t: tFake, type: 'boing' }] });
  function fake(t) { return t > tFake; }
  // 4. ...until she did it to the most feared judge in the country
  const tJ = Wt('caught', 'jueza'), tDS = Wt('caught', 'dona');
  shot(Ls('caught'), 'casino', ['M', 'J', 'X1'], (t, lt) => {
      CAS.deck.visible = false; const scared = t > tDS;
      shuffleAt(M, CAS.shuffle, t, 0, -.75, 1.5, 'fake', { x: 0, z: -1.9, ry: 15, eyes: scared ? 'wide' : 'smug', brows: scared ? 'up' : 'raise', mouth: scared ? 'jaw' : 'smirk', sweat: scared, look: [.6, 0] });
      J.set({ t, x: 2.5, z: .9, ry: -25, pose: 'idle', poseL: 'hips', eyes: t > tJ ? 'smug' : 'dot', brows: t > tJ ? 'angry' : 'flat', mouth: 'flat', look: [-.5, 0] });
      X1.set({ t, x: -2.0, z: 2.0, ry: 150, eyes: 'dot', mouth: 'flat' }); },
    (t, lt) => ({ pos: [k(lt, [[0, 5.2], [3.3, 4.6]]), 3.3, k(lt, [[0, 6.2], [3.3, 5.2]])], look: [1.8, 2.6, .2], fov: 34 }),
    () => ({ dof: { focus: 5.5, aperture: .0013, maxblur: .007 } }),
    { sfx: [{ t: tDS, type: 'stamp' }], overlay: (t, lt) => t > tDS - .05 ? title(t - tDS, 'DOÑA SENTENCIA', 'LA JUEZA MÁS TEMIDA', 400) : '' });
  // 5. the sentence
  const tPoint = Wt('judge', 'baraje');
  shot(Ls('judge'), 'court', ['J'], (t, lt) => {
      COURT.hourglass.set(seg(t, Ls('judge'), Le('judge') + .4, E.lin));
      J.set({ t, x: 0, z: -4.6, y: 1.5, ry: 0, pose: t > tPoint ? 'point' : 'idle', poseL: 'hips', eyes: 'smug', brows: 'angry', mouth: mouth('JUEZA', t, 'smirk'), look: [0, -.25] }); },
    (t, lt) => ({ pos: [k(lt, [[0, .3], [3.9, -.3]]), 2.4, k(lt, [[0, 6.5], [3.9, 5.2]])], look: [0, 4.2, -4], fov: 34 }),
    () => ({ dof: { focus: 9.5, aperture: .0008, maxblur: .006 } }), { sfx: [{ t: Wt('judge', 'morirse'), type: 'impact' }] });
  // 6. her lawyer laughed
  shot(Ls('lawyer'), 'court', ['PIO', 'MP', 'J'], (t, lt) => {
      COURT.hourglass.set(.3);
      J.set({ t, x: 0, z: -4.6, y: 1.5, ry: 0, eyes: 'smug', brows: 'angry', mouth: 'flat' });
      const laugh = t > Wt('lawyer', 'echo') - .1;
      PIO.set({ t, x: 1.0, z: 3.4, ry: -10, pose: laugh ? 'laugh' : 'idle', eyes: laugh ? 'happy' : 'dot', mouth: laugh ? 'grin' : 'smile', bob: laugh ? Math.abs(Math.sin(t * 14)) * .12 : 0 });
      MP.set({ t, x: -1.0, z: 3.4, ry: 10, pose: 'idle', eyes: 'dot', brows: 'worried', mouth: 'wavy', look: [.6, 0] }); },
    (t, lt) => ({ pos: [0, 3.2, k(lt, [[0, 11], [2.3, 10]])], look: [0, 3.0, 1.5], fov: 36 }),
    () => ({ dof: { focus: 6.8, aperture: .001, maxblur: .006 } }), { sfx: [{ t: Wt('lawyer', 'pio'), type: 'pop' }] });
  // 7. "relax, it's 52 cards. You'll be out before dinner"
  shot(Ls('lawyer2'), 'court', ['PIO', 'MP'], (t, lt) => {
      PIO.set({ t, x: 1.0, z: 3.4, ry: -25, pose: 'idle', poseR: 'present2', eyes: 'happy', brows: 'raise', mouth: mouth('PIO', t, 'grin'), look: [-.5, 0] });
      MP.set({ t, x: -1.0, z: 3.4, ry: 20, pose: 'idle', eyes: 'dot', brows: 'worried', mouth: 'smile', look: [.6, 0] }); },
    (t, lt) => ({ pos: [k(lt, [[0, 1.6], [3.6, 1.2]]), 3.4, 10.4], look: [.4, 3.0, 3.2], fov: 32 }),
    () => ({ dof: { focus: 7.2, aperture: .0012, maxblur: .007 } }));
  // 8. the maths: 52! is bigger than the number of atoms on Earth
  const tF = [Wt('fact1', 'pero'), Wt('fact1', 'ordenar'), Wt('fact1', 'atomos'), Wt('fact1', 'tierra', 0, true)];
  shot(Ls('fact1'), 'cell', [], () => { hideShuf(); }, () => ({ pos: [0, 3, 8], look: [0, 3, 0], fov: 32 }), () => ({}), {
    sfx: [{ t: tF[1], type: 'pop' }, { t: tF[2], type: 'ding' }],
    overlay(t) {
      const digits = N52.slice(0, Math.floor(clamp((t - tF[1]) / 1.6) * N52.length));
      const lines = digits.match(/.{1,18}/g) || [];
      return board(`<text y="380" x="540" font-size="96" opacity="${appear(t, tF[0])}">52 cartas</text>
        <text y="500" x="540" font-size="56" opacity="${appear(t, tF[1])}">se pueden ordenar de</text>
        ${lines.map((l, i) => `<text y="${610 + i * 70}" x="540" font-size="62" fill="#ffd23a">${l}</text>`).join('')}
        <text y="1080" x="540" font-size="56" opacity="${appear(t, tF[1] + 1.6)}">formas distintas</text>
        <g opacity="${appear(t, tF[2])}"><text y="1250" x="540" font-size="60">átomos de la Tierra:</text><text y="1350" x="540" font-size="80" fill="#9fe3ff">≈ 1 con 50 ceros</text></g>
        <g opacity="${appear(t, tF[3] - .3)}" transform="translate(540 1470)"><text font-size="64" fill="#ff8a7a">¡y la baraja tiene 68!</text></g>`);
    } });
  // 9. every human shuffling once a second since the Big Bang: no repeats
  const tG = [Ls('fact2'), Wt('fact2', 'segundo'), Wt('fact2', 'big'), Wt('fact2', 'nadie')];
  shot(Ls('fact2'), 'cell', [], () => { hideShuf(); }, () => ({ pos: [0, 3, 8], look: [0, 3, 0], fov: 32 }), () => ({}), {
    sfx: [{ t: tG[3], type: 'stamp' }],
    overlay(t) {
      const spin = t * 30;
      return board(`<g transform="translate(540 520)" opacity="${appear(t, tG[0])}"><circle r="150" fill="#3d7fc4" stroke="#f4f1e6" stroke-width="6"/>
          <path d="M-90 -60 q40 -40 80 -10 q30 30 -10 60 q-40 20 -70 -20z M30 40 q50 -30 80 10 q-10 50 -60 50z" fill="#5fae5a"/></g>
        <text y="760" x="540" font-size="60" opacity="${appear(t, tG[0])}">8.000 millones de personas</text>
        <text y="860" x="540" font-size="60" opacity="${appear(t, tG[1])}">× 1 barajada por segundo</text>
        <text y="960" x="540" font-size="60" opacity="${appear(t, tG[2])}">× 13.800 millones de años</text>
        <line x1="190" x2="890" y1="1010" y2="1010" stroke="#f4f1e6" stroke-width="5" opacity="${appear(t, tG[3])}"/>
        <text y="1150" x="540" font-size="110" fill="#ffd23a" opacity="${appear(t, tG[3])}">0 repetidas</text>
        <g transform="translate(540 1360) rotate(${spin.toFixed(0)})" opacity="${appear(t, tG[2]) * .9}"><rect x="-50" y="-70" width="100" height="140" rx="10" fill="#fbf8f0" stroke="#b3262b" stroke-width="8"/><text y="20" font-size="70" fill="#c0392b">♥</text></g>`);
    } });
  // 10. montage: day 1, year 100, year 10,000, a guard watching
  const tM = [Ls('montage'), Wt('montage', 'ano'), Wt('montage', 'ano', 1), Wt('montage', 'guardias')];
  shot(Ls('montage'), 'cell', ['MP', 'G'], (t, lt) => {
      const stage = t > tM[2] ? 2 : t > tM[1] ? 1 : 0;
      CELL.setSign(['DÍA 1', 'AÑO 100', 'AÑO 10.000'][stage]); CELL.piles.set([0, 18, 999][stage]); CELL.deck.visible = false; CELL.bars.setOpen(0);
      shuffleAt(MP, CELL.shuffle, t * (1 + stage), .6, -1.05, 1.55, 'riffle', { x: .6, z: -2.0, ry: 0, eyes: ['happy', 'dot', 'closed'][stage], brows: ['', 'worried', 'worried'][stage], mouth: ['smile', 'flat', 'wavy'][stage], look: [0, -.4] });
      G.set({ t, x: 3.2, z: 5.6, ry: -160, pose: 'behind', eyes: 'smug', brows: 'angry', mouth: 'flat', look: [-.3, 0] }); },
    (t, lt) => ({ pos: [k(lt, [[0, -1.2], [4.4, -.2]]), 3.6, 10.5], look: [.5, 2.6, -1], fov: 38 }),
    () => ({ dof: { focus: 11, aperture: .0007, maxblur: .005 } }),
    { sfx: [{ t: tM[1], type: 'whoosh' }, { t: tM[2], type: 'whoosh' }], overlay: (t) => { const lab = t > tM[2] ? 'AÑO 10.000' : t > tM[1] ? 'AÑO 100' : 'DÍA 1'; const t0 = t > tM[2] ? tM[2] : t > tM[1] ? tM[1] : tM[0]; return title(t - t0, lab, '', 360); } });
  // 11. the judge drops by: "tired, madam croupier?"
  shot(Ls('judge2'), 'cell', ['J', 'MP'], (t, lt) => {
      hideShuf(); CELL.bars.setOpen(0); CELL.piles.set(999); CELL.setSign('AÑO 10.000');
      J.set({ t, x: .4, z: 5.4, ry: 180, pose: 'idle', poseL: 'hips', eyes: 'smug', brows: 'raise', mouth: mouth('JUEZA', t, 'smirk'), look: [0, -.1] });
      MP.set({ t, x: -2.6, z: 1.8, ry: 60, pose: 'idle', eyes: 'closed', brows: 'worried', mouth: 'wavy' }); },
    (t, lt) => ({ pos: [.5, 3.3, k(lt, [[0, -1.6], [1.9, -1.0]])], look: [.4, 3.2, 6], fov: 34 }),
    () => ({ expo: .95, dof: { focus: 7, aperture: .0012, maxblur: .007 } }));
  // 12. Pío finally wins an appeal
  shot(Ls('appeal'), 'cell', ['PIO'], (t, lt) => {
      hideShuf(); const x = lerp(-6, .4, E.out(clamp(lt / 1.4))), arrived = lt > 1.4;
      PIO.set({ t, x, z: 5.6, ry: arrived ? 180 : 90, legs: arrived ? 'stand' : 'walk', walk: t * 10, pose: 'idle', poseR: 'cheer', itemR: PIO.userPaper, eyes: 'happy', mouth: 'grin' }); },
    (t, lt) => { const x = lerp(-6, .4, E.out(clamp(lt / 1.4))); return { pos: [x * .6 + .2, 3.3, -1.4], look: [x * .9, 3.0, 6], fov: 38 }; }, () => ({ expo: .95 }), { sfx: [{ t: Ls('appeal') + .2, type: 'whoosh' }] });
  // 13. "good news! You can shuffle however you like"
  shot(Ls('pio'), 'cell', ['PIO'], (t, lt) => {
      hideShuf(); PIO.set({ t, x: .4, z: 5.4, ry: 180, pose: 'idle', poseR: 'cheer', itemR: PIO.userPaper, eyes: 'happy', brows: 'raise', mouth: mouth('PIO', t, 'grin') }); },
    (t, lt) => ({ pos: [.5, 3.3, -.8 + lt * .3], look: [.4, 3.4, 6], fov: 32 }), () => ({ expo: .95, dof: { focus: 6, aperture: .0013, maxblur: .007 } }), { sfx: [{ t: Ls('pio'), type: 'ding' }] });
  // 14. the twist: her old trick, shuffling without shuffling
  const tTr = Wt('twist', 'truco'), tFk = Wt('twist', 'barajo');
  shot(Ls('twist'), 'cell', ['MP'], (t, lt) => {
      CELL.piles.set(999); CELL.setSign('AÑO 10.000'); CELL.deck.visible = false;
      shuffleAt(MP, CELL.shuffle, t, .6, -1.05, 1.55, t > tFk ? 'fake' : 'still', { x: .6, z: -2.0, ry: 0, eyes: t > tTr ? 'smug' : 'dot', brows: t > tTr ? 'raise' : '', mouth: t > tTr ? 'smirk' : 'flat', look: t > tTr ? [.5, .1] : [0, -.4] }); },
    (t, lt) => ({ pos: [.6, 3.0, k(lt, [[0, 4.2], [3.8, 3.0]])], look: [.6, 2.6, -1.6], fov: 32 }),
    () => ({ dof: { focus: 4.5, aperture: .0016, maxblur: .008 } }), { sfx: [{ t: tTr, type: 'snap' }, { t: tFk, type: 'boing' }] });
  // 15. repeated deck! 10,000 years, out in one second
  const tRep = Ls('twist2'), tOut = Wt('twist2', 'salio');
  shot(tRep, 'cell', ['MP', 'G'], (t, lt) => {
      hideShuf(); CELL.piles.set(999); CELL.setSign('AÑO 10.000'); CELL.deck.visible = true; CELL.bars.setOpen(seg(t, tOut - .6, tOut, E.out));
      const walk = clamp((t - tOut) / 1.6);
      MP.set({ t, x: lerp(.6, 2.0, walk), z: lerp(-2.0, 5.5, walk), ry: walk > 0 ? 20 : 0, legs: walk > 0 && walk < 1 ? 'walk' : 'stand', walk: t * 9, pose: walk > 0 ? 'cheer' : 'armsUp', eyes: 'happy', mouth: 'grin', bob: Math.abs(Math.sin(t * 9)) * .1 });
      G.set({ t, x: 3.4, z: 5.8, ry: -140, pose: 'idle', eyes: 'wide', brows: 'up', mouth: 'jaw' }); },
    (t, lt) => ({ pos: [k(lt, [[0, -.5], [3.5, -2.5]]), 3.8, 11.5], look: [.8, 2.6, 1], fov: 38 }),
    () => ({ dof: { focus: 10, aperture: .0007, maxblur: .005 } }),
    { sfx: [{ t: tRep + .05, type: 'stamp' }, { t: tOut - .5, type: 'clatter' }], overlay: (t) => stamp(t, tRep + .05, 'BARAJA REPETIDA', 640) });
  // 16. "and never set foot in a casino again"
  shot(Ls('judge3'), 'court', ['J'], (t, lt) => {
      COURT.hourglass.set(1);
      J.set({ t, x: 0, z: -4.6, y: 1.5, ry: 0, pose: 'point', poseL: 'hips', eyes: 'smug', brows: 'angry', mouth: mouth('JUEZA', t, 'flat'), look: [0, -.25] }); },
    (t, lt) => ({ pos: [0, 2.8, 4.6 - lt * .3], look: [0, 4.3, -4], fov: 30 }), () => ({ dof: { focus: 9, aperture: .0008, maxblur: .006 } }));
  // 17. "relax, your honour. I'm a lawyer now."
  shot(Ls('button'), 'court', ['MA', 'PIO'], (t, lt) => {
      COURT.hourglass.set(1); const wink = t > Wt('button', 'ahora');
      MA.set({ t, x: -.9, z: 3.4, ry: 15, pose: 'idle', poseL: 'hips', itemR: MA.userCase, eyes: wink ? 'smug' : 'happy', brows: 'raise', mouth: mouth('MARTA', t, 'smirk'), blink: wink && t < Wt('button', 'ahora') + .5 });
      PIO.set({ t, x: 1.2, z: 3.4, ry: -25, pose: wink ? 'scared' : 'idle', eyes: wink ? 'wide' : 'dot', brows: wink ? 'up' : '', mouth: wink ? 'jaw' : 'smile', look: [-.6, 0] }); },
    (t, lt) => ({ pos: [k(lt, [[0, -.2], [2.3, .2]]), 3.4, k(lt, [[0, 11.2], [2.3, 10.4]])], look: [.15, 3.0, 2.8], fov: 34 }),
    () => ({ dof: { focus: 6, aperture: .0012, maxblur: .007 } }), { sfx: [{ t: Wt('button', 'abogada') + .3, type: 'ding' }] });

  // every frame starts from a clean state (frames render out of order)
  S.forEach((s, i) => { const p = s.pose, inside = [0, 1, 13].includes(i); s.pose = (t, lt) => { hideShuf(); CAS.deck.visible = true; CELL.deck.visible = true; CELL.bars.root.visible = !inside; p(t, lt); }; });
  return S;
}
