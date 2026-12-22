/* type.js - the flickering lyric type.
   Each word sits in a slot measured from the original video and swaps font every 5 frames on its own phase.
   Frames are 1-based at 30 fps, the same numbering as the original. */
(function () {
const { hash, clamp } = window.U;
const TY = window.TY = {};

// font -> weight class (3 heavy, 2 medium, 1 light), used so neighbouring swaps contrast
const CLASS = { Anton: 3, Freeman: 3, Marker: 3, Bebas: 3, Kalam: 3, Fjalla: 2, Oswald: 2, BigShoulders: 2, PTNarrow: 2, PatrickHand: 2, Gaegu: 2, Caveat: 2, Elite: 2, Iceland: 2, Amatic: 2, NanumPen: 2, IndieFlower: 1, Shadows: 1, Pompiere: 1, Poiret: 1, Didone: 1, Cormorant: 1 };
// [font, 't' as written | 'u' upper case]
const POOL = [['Anton', 't'], ['Anton', 'u'], ['Fjalla', 't'], ['Fjalla', 'u'], ['Oswald', 'u'], ['Freeman', 'u'], ['Freeman', 't'], ['Bebas', 'u'], ['BigShoulders', 't'], ['PTNarrow', 't'], ['PTNarrow', 'u'],
  ['PatrickHand', 't'], ['PatrickHand', 'u'], ['Gaegu', 't'], ['NanumPen', 't'], ['IndieFlower', 't'], ['Shadows', 't'], ['Shadows', 'u'], ['Caveat', 't'], ['Kalam', 't'], ['Kalam', 'u'], ['Marker', 'u'],
  ['Amatic', 'u'], ['Pompiere', 't'], ['Poiret', 't'], ['Poiret', 'u'], ['Iceland', 't'], ['Iceland', 'u'], ['Elite', 't'], ['Didone', 't'], ['Didone', 'u'], ['Cormorant', 't']];

/* [text, first frame, last frame + 1, centre x, baseline, ink width, max cap height, swap phase, explicit font list] */
const DS = 'DEEPSEEK';
const W = TY.WORDS = [
  // They call me DEEPSEEK
  ['They', 16, 84, 164, 203, 250, 112, 3, 'Anton Shadows AntonU Fjalla'], ['call', 24, 84, 494, 203, 220, 112, 2, 'MarkerU'], ['me', 39, 84, 836, 206, 184, 100, 1, 'Kalam'],
  [DS, 46, 84, 532, 466, 932, 230, 0, 'Freeman Fjalla BigShoulders Oswald Kalam Anton PatrickHand Fjalla'],
  // Trained on OODLES of text
  ['Trained', 84, 136, 326, 202, 458, 118, 1, 'Caveat Kalam IndieFlower PTNarrowU'], ['on', 91, 136, 794, 198, 128, 84, 2], ['OODLES', 99, 136, 432, 470, 736, 246, 3, 'Elite Anton Shadows Poiret Elite Marker BigShoulders Amatic'],
  ['of', 114, 136, 905, 330, 104, 108, 2], ['text', 121, 136, 903, 428, 116, 72, 3],
  // I predict what comes next
  ['I', 136, 214, 112, 208, 62, 98, 1], ['predict', 144, 214, 508, 206, 378, 116, 4], ['what', 151, 214, 880, 203, 268, 104, 4], ['comes', 159, 214, 300, 407, 380, 128, 4], ['next', 166, 214, 775, 397, 304, 118, 2, 'MarkerU'],
  // L L M DEEPSEEK
  ['L', 214, 301, 112, 246, 128, 176, 4], ['L', 229, 301, 437, 246, 126, 190, 4], ['M', 241, 301, 834, 246, 152, 196, 1],
  [DS, 253, 301, 529, 533, 984, 262, 0, 'Iceland Oswald Caveat BigShoulders Elite Kalam Freeman Gaegu Amatic Poiret Kalam'],
  // With incredible SPEED
  ['With', 301, 358, 168, 198, 228, 118, 3], ['incredible', 309, 358, 650, 200, 572, 108, 4], ['SPEED', 324, 358, 486, 474, 806, 250, 1, 'Fjalla Amatic Caveat NanumPen Gaegu Shadows Iceland PatrickHand'],
  // I give the answers you need
  ['I', 358, 406, 109, 200, 62, 98, 2], ['give', 361, 406, 430, 204, 236, 116, 1], ['the', 369, 406, 778, 203, 220, 116, 2], ['answers', 376, 406, 380, 412, 530, 124, 4], ['you', 379, 406, 888, 326, 112, 62, 0], ['need', 384, 406, 896, 412, 124, 70, 1],
  // They call me DEEPSEEK (colour)
  ['They', 421, 529, 166, 206, 250, 112, 0, 'PatrickHand'], ['call', 433, 529, 504, 206, 222, 112, 4], ['me', 447, 529, 848, 209, 186, 100, 4],
  [DS, 459, 529, 532, 488, 964, 262, 2, 'Poiret Pompiere Bebas Oswald Amatic Caveat Elite Didone Gaegu Anton Marker BigShoulders Shadows Marker PatrickHand'],
].map(([s, t0, t1, cx, base, w, h, ph, list], k) => {
  const sw = [t0]; for (let f = t0 + 2; f < t1; f++) if (f % 5 === ph % 5) sw.push(f);
  const big = s.length > 1 && s === s.toUpperCase(), fixed = (list || '').split(' ').filter(Boolean).map(x => x.endsWith('U') && CLASS[x.slice(0, -1)] ? [x.slice(0, -1), 'u'] : [x, 't']);
  const seq = []; let r = 0;
  sw.forEach((f, i) => {
    if (fixed[i]) { seq.push(fixed[i]); return; }
    for (let g = 0; g < 60; g++) { // seeded pick: not a recent font, and usually a different weight than the last one
      const c = POOL[Math.floor((hash(k, r++, 77) * .5 + .5) * .9999 * POOL.length)];
      const last = seq.slice(-4).map(q => q[0]), prev = seq[seq.length - 1];
      if (last.includes(c[0])) continue; if (prev && CLASS[prev[0]] === CLASS[c[0]] && g < 40) continue;
      if (big && ['Cormorant', 'Pompiere'].includes(c[0])) continue;
      seq.push(c); break;
    }
  });
  return { s, t0, t1, cx, base, w, h, sw, seq, k };
});

const cache = {};
function metrics(ctx, font, s) {
  const key = font + '|' + s; if (cache[key]) return cache[key];
  ctx.save(); ctx.font = `200px ${font}`; ctx.textAlign = 'left'; ctx.textBaseline = 'alphabetic'; const m = ctx.measureText(s); ctx.restore();
  return cache[key] = { l: -m.actualBoundingBoxLeft / 200, r: m.actualBoundingBoxRight / 200, a: m.actualBoundingBoxAscent / 200, d: m.actualBoundingBoxDescent / 200 };
}
TY.put = (ctx, font, s, cx, base, w, h, rot = 0) => { // fit the ink box to the slot width, capped by height
  const m = metrics(ctx, font, s), size = Math.min(w / (m.r - m.l), h / m.a);
  ctx.save(); ctx.translate(cx, base); ctx.rotate(rot); ctx.font = `${size}px ${font}`; ctx.textAlign = 'left'; ctx.textBaseline = 'alphabetic'; ctx.fillText(s, -(m.l + m.r) / 2 * size, 0); ctx.restore();
};
TY.draw = (ctx, f, ink) => {
  ctx.fillStyle = ink;
  for (const o of W) {
    if (f < o.t0 || f >= o.t1) continue;
    let i = 0; while (i + 1 < o.sw.length && f >= o.sw[i + 1]) i++;
    const [font, c] = o.seq[i], s = c === 'u' ? o.s.toUpperCase() : o.s;
    TY.put(ctx, font, s, o.cx, o.base + 3 * hash(o.k, i, 5), o.w, o.h, .026 * hash(o.k, i, 9));
  }
};
TY.CLASS = CLASS;
})();
