"""edit.py - the choreography. state(t) returns the whole scene at any instant.

Twelve bars (the twelve rays of the logo) play every part. Cuts sit on the beat, a second action on the half beat.
  beat  time   word                 the twelve bars are
   -    0.00   El mejor modelo es   the text caret (all twelve inside one)
   0    1.82   YO                   the letter O, which opens into the spark
   1    2.37   CLAUDE               the spark, hero shot
   2    2.92   PROGRAMO             </>, then lines of code
   3    3.48   CONSTRUYO            the 12 edges of a cube
   4    4.03   RAZONO               12 blocks of an impossible triangle, then the trick revealed
   5    4.58   INVESTIGO            12 base pairs of DNA, unzipping
   6    5.13   COMPONGO             the 12 keys of an octave
   7    5.68   DISEÑO               the 12 hues of the colour wheel
   8    6.23   NO DUERMO            the 12 hours of a clock: night, day, night
   9    6.79   TODO A LA VEZ        pull back: everything at once
  10    7.34   +INFINITE AURA       lights out, the spark is the only lamp
  11    7.89   CLAUDE               camera drops: seen from the side the spark is a crown
  12    8.44   ¿Y este edit?        the caret again
  13    8.99   TAMBIÉN YO           the O again; the crown lands on beat 14
"""
import os, numpy as np
from engine import *
from PIL import Image, ImageDraw, ImageFont

FPS, FRAMES = 60, 594
T0, BEAT = 1.8204, .551588                    # drop and beat length, measured on the track
K = lambda k: np.floor((T0 + k * BEAT) * FPS + 1e-6) / FPS   # any beat snapped to a frame (never late)
H, Q = BEAT / 2, BEAT * .75                   # half and three quarter beat inside the current shot; play() sets the frame-exact values
STABS = [K(k) for k in (-2.5, -2, -1.5, -1, -.5)]
MODEL = os.environ.get('EDIT_MODEL', '')      # optional model name for beat 1 and the signature; empty = just the brand name
FONTS = os.environ.get('EDIT_FONTS', os.path.join(HERE, 'fonts'))

IVORY, INK, CLAY, SKY, OLIVE, FIG, NIGHT, KRAFT, WHITE, LILAC = '#F2EDE3', '#1B1815', '#D97757', '#6A9BCC', '#788C5D', '#C46686', '#1D2742', '#D4A27F', '#FAF9F5', '#CBC4E3'
RUST, STEEL, SUN = '#A9482A', '#3E5C76', '#F3CF86'
TAU = 2 * np.pi

# base x, y, tip x, y (logo units from the hub, y up), half width at base and tip: fitted to the official mark (95.5 % overlap)
RAYS = np.array([(.09, .05, -6.04, 11.84, 1., 1.49), (.24, -.03, 1.88, 11.58, .65, 1.11), (.52, -.41, 7.98, 9.03, 1.66, 1.34), (.10, -.47, 11.59, 1.91, 1.02, .87), (-.12, -.85, 11.69, -2.58, .35, 1.24), (-.06, -.07, 9.04, -8., .90, .59),
  (-.46, -.31, 5.98, -10.03, 1.02, 1.), (.74, -.11, -.98, -11.96, .44, 1.06), (.72, -.56, -6.62, -10.05, .77, .80), (.18, -.29, -9.66, -6.37, .72, .98), (-.03, -.51, -12.25, .16, .56, .76), (-.17, -.24, -10.27, 7.01, .94, 1.23)])
ANG = np.arctan2(RAYS[:, 3], RAYS[:, 2]); CLOCKWISE = np.argsort(-ANG)   # bar index order around the circle

# ---------------------------------------------------------------- easing
def cl(x, a=0., b=1.): return np.clip(x, a, b)
def ss(a, b, x): x = cl((x - a) / (b - a)); return x * x * (3 - 2 * x)
def lerp(a, b, k): return a + (b - a) * k
def out(x, p=3): return 1 - (1 - cl(x)) ** p
def spring(u, f=4.6, z=.42):
    """0 -> 1 with overshoot; f in Hz"""
    u = np.maximum(u, 0.); w = TAU * f; d = w * np.sqrt(1 - z * z); return 1 - np.exp(-z * w * u) * (np.cos(d * u) + z * w / d * np.sin(d * u))
LEAD = .036                                   # springs peak about this long after they start: begin early so the peak is on the hit
def kick(u, tau=.07): return np.where(np.asarray(u) >= 0, np.exp(-np.maximum(u, 0) / tau), 0.)
def ring(u, f=6.5, tau=.075): return np.where(np.asarray(u) >= 0, np.exp(-np.maximum(u, 0) / tau) * np.sin(TAU * f * np.maximum(u, 0)), 0.)   # hit that starts at zero
def rnd(i, s=0): x = np.sin(np.asarray(i, float) * 127.1 + s * 311.7) * 43758.5453; return x - np.floor(x)
I12 = np.arange(12)

# ---------------------------------------------------------------- type on the wall
PX = 200                                       # texture pixels per world unit
def font(name, size, **ax):
    f = ImageFont.truetype(f'{FONTS}/{name}.ttf', size); v = []
    for a in f.get_variation_axes(): n = a['name'].decode() if isinstance(a['name'], bytes) else a['name']; v.append(ax.get({'Weight': 'wght', 'Width': 'wdth', 'Optical Size': 'opsz'}.get(n, n), a['default']))
    f.set_variation_by_axes(v); return f
def heavy(size): return font('anybody', size, wght=860, wdth=50)
def book(size): return font('newsreader', size, wght=470, opsz=72)
def sheet(bg): return Image.new('RGB', (int(10.8 * PX), int(14.4 * PX)), bg)
def block(im, text, x0, y0, w, h, col):
    """heavy capitals stretched to fill a box: left x0, baseline y0, width w, cap height h (world units)"""
    f = heavy(600); b = f.getbbox(text, anchor='ls'); cap = -f.getbbox('H', anchor='ls')[1]; pad = 20; m = Image.new('L', (b[2] - b[0] + 2 * pad, b[3] - b[1] + 2 * pad), 0); ImageDraw.Draw(m).text((pad - b[0], pad - b[1]), text, font=f, fill=255, anchor='ls')
    kx, ky = w * PX / (b[2] - b[0]), h * PX / cap; m = m.resize((int(m.width * kx), int(m.height * ky)), Image.LANCZOS); im.paste(col, (int((x0 + 5.4) * PX - pad * kx), int((7.2 - y0) * PX - (pad - b[1]) * ky)), m); return im
_tex = {}
def tex(key, make):
    if key not in _tex: _tex[key] = np.ascontiguousarray(np.asarray(make().convert('RGB')))
    return _tex[key]
WX, WY, WW, WH = -4.72, -6.40, 9.44, 2.95      # the word block at the foot of the frame
def word(text, bg, col): return tex((text, bg, col), lambda: block(sheet(bg), text, WX, WY, WW, WH, col))
def slam(u, k=1.9, tau=.045):
    """the word hits the wall stretched to the ceiling and collapses onto its baseline"""
    sy = 1 + k * np.exp(-np.maximum(u, 0) / tau) - .10 * ring(u - .05, 5.5, .07); return (0, WY - WY * sy, 1, sy, 0)
class Typed:
    """serif text that appears word by word, and where its caret stands after each word"""
    def __init__(s, lines, width, y, lead):
        f = book(1000); s.size = width / max(f.getlength(l) for l in lines) * 1000; e = s.size / 1000; s.x0 = -width / 2 - .12; s.words = []; s.stop = [(s.x0 + .06, y)]
        for r, l in enumerate(lines):
            ws = l.split(' ')
            for i, w in enumerate(ws): s.words.append((w, s.x0 + f.getlength(' '.join(ws[:i]) + ' ' * (i > 0)) * e, y - r * lead)); s.stop.append((s.x0 + f.getlength(' '.join(ws[:i + 1])) * e + .19, y - r * lead))
    def sheet(s, n):
        def make():
            im = sheet(IVORY); f = book(int(s.size * PX)); d = ImageDraw.Draw(im)
            for w, x, y in s.words[:n]: d.text(((x + 5.4) * PX, (7.2 - y) * PX), w, font=f, fill=INK, anchor='ls')
            return im
        return tex((id(s), n), make) if n else None
    def caret(s, n): x, y = s.stop[n]; return x, y + .31 * s.size

# ---------------------------------------------------------------- the twelve bars, arranged
def spark(k=.36, at=(0, 1.6, .9), d=.42, rot=0., grow=1., rad=.17, **kw):
    """the mark; grow stretches the rays outwards (scalar or per ray)"""
    a = RAYS[:, :2] * k; b = a + (RAYS[:, 2:4] * k - a) * np.reshape(np.broadcast_to(grow, (12,)), (12, 1)); o = seg(np.c_[a, np.zeros(12)], np.c_[b, np.zeros(12)], RAYS[:, 4] * k, d, w1=RAYS[:, 5] * k, rad=rad, **kw); return o.move(q=qaxis([0, 0, 1], rot)).move(t=at)
def hub(k=.36, at=(0, 1.6, .9), d=.42, rad=.17, s=1., **kw): return Bars(1, pos=at, half=[2.05 * k * max(s, .01), 1, d], type=DISC, rad=rad, **kw)
def letter_o(at, r=1.93, w=.62, d=.5, rot=0., col=IVORY):
    """twelve blocks around a circle: a capital O"""
    th = np.empty(12); th[CLOCKWISE] = np.pi / 2 + .26 - TAU * I12 / 12; th = th + rot; c = np.c_[np.cos(th), np.sin(th), 0 * th] * r; t = np.c_[-np.sin(th), np.cos(th), 0 * th] * ((r + w) * np.tan(np.pi / 12) + .03); return seg(c - t, c + t, w, d, rad=.16, c1=srgb(col)).move(t=at)
def letter_y(at, h=5.05, w=.62, d=.5, col=IVORY):
    x, y, z = at; return Bars.cat(seg([[x, y + .1, z], [x, y + .1, z], [x, y + .3, z]], [[x - 1.62, y + h / 2, z], [x + 1.62, y + h / 2, z], [x, y - h / 2, z]], w, d, rad=.16, c1=srgb(col)), Bars(1, pos=[x, y + .12, z], half=[.60, 1, d], type=DISC, rad=.05, c1=srgb(col)))
def caret(at, h=1.7, w=.085, z=.2, d=.16, col=CLAY):
    """all twelve bars inside one text cursor"""
    at = np.asarray(at, float); return seg(np.tile([at[0], at[1] - h / 2, z], (12, 1)), np.tile([at[0], at[1] + h / 2, z], (12, 1)), w, d, rad=.05, c1=srgb(col))
def code(u, at=(0, 1.75, .8)):
    w, d = .36, .40; g = .05; x, y, z = at; q = spring(u - H, 4.2, .5); A = []; B = []
    for s in (-1, 1):
        tip = np.array([s * (4.05 + .2 * q), y])
        for v in (1, -1):
            e = np.array([s * (2.2 + .2 * q), y + v * 2.35]); m = (tip + e) / 2; dv = (e - tip) / np.linalg.norm(e - tip) * g; A += [tip, m + dv]; B += [m - dv, e]
    for i in range(4):   # the slash falls apart into four lines of code
        a0 = np.array([-1.05 + 2.1 * i / 4, y - 3.1 + 6.2 * i / 4]); b0 = a0 + np.array([2.1, 6.2]) / 4 * .955; L = (2.2, 3.0, 1.5, 2.6)[i]; yy = y - 1.95 + 1.3 * i; a1 = np.array([-1.55 + (0, .5, .5, 0)[i], yy]); b1 = a1 + [L * (.25 + .75 * spring(u - H - .035 * (3 - i), 3.6, .6)), 0]; A.append(lerp(a0, a1, q)); B.append(lerp(b0, b1, q))
    A = np.c_[A, np.full(12, z)]; B = np.c_[B, np.full(12, z)]; o = seg(A, B, w, d, rad=.15, c1=srgb(CLAY)); k = cl(q)[()]
    for i, c in enumerate((SKY, OLIVE, INK, FIG)): o.c1[8 + i] = lerp(srgb(CLAY), srgb(c), k)
    return o
E12 = [(a, b) for a in range(8) for b in range(a + 1, 8) if bin(a ^ b).count('1') == 1]
def cube(u, at=(0, 2.0, 4.25), size=4.15, w=.25, a0=.62):
    V = np.array([[(i & 1) * 2 - 1, (i >> 1 & 1) * 2 - 1, (i >> 2 & 1) * 2 - 1] for i in range(8)]) * size / 2; a = np.array([V[i] for i, _ in E12]); b = np.array([V[j] for _, j in E12]); e = (b - a) / size * w * .98
    o = seg(a - e, b + e, w, w, rad=.08, c1=srgb(CLAY)); ax = np.argmax(np.abs(b - a), 1)
    for i in range(12): o.quat[i] = qframe((b - a)[i], np.eye(3)[(ax[i] + 1) % 3])
    q = qmul(qaxis([1, 0, 0], .52), qaxis([0, 1, 0], a0 + .55 * u + np.pi / 2 * spring(u - H + LEAD, 3.6, .45))); return o.move(q=q, k=1 + .14 * ring(u)).move(t=at)
def _iso(): # turns the (1, 1, 1) direction towards the viewer
    z = np.ones(3) / 3 ** .5; x = np.array([1, -1, 0]) / 2 ** .5; m = np.stack([x, np.cross(z, x), z]); w = np.sqrt(max(1e-9, 1 + np.trace(m))) / 2; return np.array([w, (m[2, 1] - m[1, 2]) / (4 * w), (m[0, 2] - m[2, 0]) / (4 * w), (m[1, 0] - m[0, 1]) / (4 * w)])
QISO = _iso(); ARMS = np.array([srgb(CLAY)] * 4 + [srgb(IVORY)] * 4 + [srgb(KRAFT)] * 4)
def penrose(u, at=(0, 1.75, 6.), s=1.56):
    """twelve cubes along x, y, z. Seen along (1,1,1) the open chain closes into a triangle that cannot exist"""
    P = np.array([(i, 0, 0) for i in range(4)] + [(4, i, 0) for i in range(4)] + [(4, 4, i) for i in range(4)], float); o = Bars(12, pos=P, half=.4985, rad=.035, c1=ARMS); o.type[11] = 3; o = o.move(q=QISO); m = o.pos[[0, 4, 8]].mean(0); o.pos[:, :2] -= m[:2]; o.pos[:, 2] -= o.pos[:, 2].mean()
    r = spring(u - H + LEAD, 3.2, .55); return o.move(q=qaxis([0, 1, 0], -.92 * r - .45 * spring(u - Q, 4, .6)), k=s * (1 + .07 * ring(u)) * (1 - .10 * r)).move(t=at)
def dna(u, at=(.1, 2.25, 2.6), L=8.3, R=1.85, tilt=-.34):
    """12 rungs, half clay half ivory (one block of 12 bars each), two strands"""
    f = (I12 - 5.5) / 11; ph = .60 * (I12 - 5.5) + 3.1 * u + 1.5 * spring(u - H, 2.6, .7) + .5; un = 1.0 * spring(u - H - .03 * np.abs(I12 - 11) / 11, 2.8, .6); d = np.c_[np.cos(ph), 0 * ph, np.sin(ph)]; c = np.c_[0 * f, f * L, 0 * f]; g = d * (.07 + un)[:, None]; r = d * (R + un)[:, None]
    parts = [seg(c - g, c - r, .19, .19, rad=.15, up=(0, 1, 0), c1=srgb(CLAY)), seg(c + g, c + r, .19, .19, rad=.15, up=(0, 1, 0), c1=srgb(IVORY))]
    for s, col in ((-1, RUST), (1, KRAFT)): e = c + s * r; parts += [Bars(12, pos=e, half=.36, rad=.36, c1=srgb(col)), seg(e[:-1], e[1:], .13, .13, rad=.12, up=(.3, .2, .9), c1=srgb(col))]
    q = qaxis([0, 0, 1], tilt); return [p.move(q=q, k=1 + .10 * ring(u)).move(t=at) for p in parts]
KEYS = [('w', 0), ('b', .5), ('w', 1), ('b', 1.5), ('w', 2), ('w', 3), ('b', 3.5), ('w', 4), ('b', 4.5), ('w', 5), ('b', 5.5), ('w', 6)]
def piano(u, at=(0, 1.85, 0)):
    p = np.zeros(12)
    for t0, ch in ((0, (0, 4, 7)), (.138, (2,)), (.207, (3,)), (H, (5, 9, 0)), (H + .138, (7,)), (H + .207, (8, 11))): p[list(ch)] = np.maximum(p[list(ch)], ss(-.02, .012, u - t0) * (1 - ss(.10, .19, u - t0)))
    A, B, W_, D, C1 = [], [], [], [], []
    for i, (t, x) in enumerate(KEYS):
        X = (x - 3) * 1.33; wht = t == 'w'; L = 6.7 if wht else 4.1; top = at[1] + 3.35; z = .55 if wht else 1.05; A.append([at[0] + X, top, z]); B.append([at[0] + X, top - L, z - .42 * p[i]]); W_.append(.62 if wht else .41); D.append(.5 if wht else .55); C1.append(lerp(srgb(IVORY if wht else INK), srgb(CLAY) * (1.2 if wht else 1), p[i]))
    return seg(A, B, np.array(W_), np.array(D), rad=.12, c1=np.array(C1), rough=.3)
def oklch(L, C, h):
    a, b = C * np.cos(h), C * np.sin(h); l, m, s = (L + .3963377774 * a + .2158037573 * b) ** 3, (L - .1055613458 * a - .0638541728 * b) ** 3, (L - .0894841775 * a - 1.291485548 * b) ** 3; return np.clip([4.0767416621 * l - 3.3077115913 * m + .2309699292 * s, -1.2684380046 * l + 2.6097574011 * m - .3413193965 * s, -.0041960863 * l - .7034186147 * m + 1.707614701 * s], 0, 1)
HUES = np.array([oklch(.72 if i not in (2, 3) else .82, .185, .55 + TAU * i / 12) for i in range(12)])
def wheel(u, at=(0, 2.0, .95), rin=1.1, rout=4.1):
    th = np.empty(12); th[CLOCKWISE] = np.pi / 2 - TAU * I12 / 12; th = th - 1.3 * out(u / .5, 4) + 1.3 - TAU / 12 * 2 * spring(u - H, 3.4, .5) - .25 * u; d = np.c_[np.cos(th), np.sin(th), 0 * th]; b = seg(d * rin, d * rout, .22, .34, w1=.90, rad=.19); b.quat = qmul(b.quat, qaxis(np.tile([1., 0, 0], (12, 1)), np.full(12, .75 * spring(u - H, 3, .5)))); c = np.empty((12, 3)); c[CLOCKWISE] = HUES; b.c1 = c; return b.move(k=1 + .08 * ring(u)).move(t=at)
def clock(u, at=(0, 1.95, .7), hand=IVORY, mark=CLAY):
    o = CLOCKWISE; th = np.empty(12); th[o] = np.pi / 2 - TAU * I12 / 12; big = np.zeros(12, bool); big[o[::3]] = True; r0 = np.where(big, 2.75, 3.25); d = np.c_[np.cos(th), np.sin(th), 0 * th]; p = [seg(d * r0[:, None], d * 4.25, np.where(big, .36, .24), .36, rad=.13, c1=srgb(mark))]
    s = 1.2 + 8.5 * u + 2.6 * spring(u - H, 3, .6) + 2.0 * spring(u - Q, 4, .6)
    for a, L, w, z in ((-s, 2.95, .20, .35), (-s / 12 + .9, 1.95, .28, .05)): v = np.array([np.cos(np.pi / 2 + a), np.sin(np.pi / 2 + a), 0]); p.append(seg([-v * .6 + [0, 0, z]], [v * L + [0, 0, z]], w, .14, rad=.1, c1=srgb(hand)))
    p.append(Bars(1, pos=[0, 0, .3], half=[.44, 1, .34], type=DISC, rad=.12, c1=srgb(hand))); return [q.move(k=1 + .08 * ring(u)).move(t=at) for q in p]
def meters(u, at=(0, 0, .5)):
    h = 1.6 + 5.4 * np.abs(np.sin(I12 * 1.7 + u * 9)) * (.45 + .55 * kick(u % H, .16)); x = (I12 - 5.5) * .72; return seg(np.c_[x, np.full(12, -3.6), 0 * x], np.c_[x, -3.6 + h, 0 * x], .27, .4, rad=.12, c1=srgb(IVORY)).move(t=at)
def crown(r0=1.95, r1=2.75, tips=1., rise=1., col=CLAY, pearl=IVORY):
    """the same twelve rays, folded up: from above it is the logo, from the side a crown"""
    hgt = np.empty(12); hgt[CLOCKWISE] = np.where(I12 % 2 == 0, 4.3, 3.0); d = np.c_[np.cos(ANG), np.sin(ANG), 0 * ANG]; A = d * r0 + [0, 0, .45]; B = d * np.where(hgt > 4, r1 + .35, r1)[:, None] + np.c_[0 * ANG, 0 * ANG, hgt]; t = max(tips, 1e-3)
    return [seg(A, B, .52, .20, w1=.16, up=d, rad=.09, c1=srgb(col)), Bars(1, pos=[0, 0, .56 - 1.25 * (1 - rise)], half=[r0 + .22, 1, .54], w0=.17, type=RING, rad=.08, c1=srgb(col)), Bars(12, pos=B + d * .06 + [0, 0, .12], half=.28 * t, rad=.28 * t, c1=srgb(pearl))]
def confetti(u, n, at, seed, cols, v=1., g=7., size=1.25):
    i = np.arange(n); a = TAU * rnd(i, seed); sp = v * (16 + 46 * rnd(i, seed + 1) ** .7); e = (1 - np.exp(-6.5 * u)) / 6.5; vel = np.c_[np.cos(a) * sp, np.sin(a) * sp + 9 * v, v * (6 + 36 * rnd(i, seed + 2))]; p = np.asarray(at, float) + vel * e; p[:, 1] -= .5 * g * u * u; p[:, 2] = np.maximum(p[:, 2], .06); ax = np.c_[rnd(i, seed + 3), rnd(i, seed + 4), rnd(i, seed + 5)] - .5 + 1e-3
    return Bars(n, pos=p, quat=qaxis(ax, 6 * rnd(i, seed + 6) + (6 + 22 * rnd(i, seed + 7)) * u), half=np.c_[.10 + .10 * rnd(i, seed + 8), .07 + .05 * rnd(i, seed + 9), np.full(n, .02)] * size, rad=.018, c1=np.array([srgb(c) for c in cols])[(rnd(i, seed + 10) * len(cols)).astype(int)], rough=.6)

# ---------------------------------------------------------------- light and camera
KEY = np.array([-16., 21., 37.])
def key(az=0., power=.90, rad=2.4, col=(1, .985, .955), pos=KEY):
    c, s = np.cos(az), np.sin(az); return light([pos[0] * c - pos[1] * s, pos[0] * s + pos[1] * c, pos[2]], rad, col, power)
ENV = np.array([.245, .25, .27])
HITS = [(T0 + BEAT * k / 2, (1.6 if k == 0 else 1. if k % 8 == 0 else .62 if k % 2 == 0 else .42)) for k in range(30)]
def shake(t):
    v = np.zeros(3)
    for j, (h, a) in enumerate(HITS):
        u = t - h + .012
        if 0 <= u < .45: e = a * np.exp(-u / .062); v += e * np.array([np.sin(u * 86 + j), np.cos(u * 97 + 2 * j), np.sin(u * 71 + 3 * j) * .8])
    return v
def cam(t, at=(0, 0, 0), dist=24., yaw=0., pitch=0., roll=0., sh=1., **kw):
    s = shake(t) * sh; at = np.asarray(at, float); return orbit(at + np.array([.055 * s[0], .06 * s[1], 0]) * dist / 24, dist, yaw + .006 * s[0], pitch + .006 * s[1], roll=roll + .010 * s[2], **kw)
def swing(u, a, b, tau=.075): return b + (a - b) * np.exp(-u / tau)
def whip(c, yaw, pitch):
    """turn a finished camera around the middle of the wall"""
    q = qmul(qaxis([0, 1, 0], yaw), qaxis([1, 0, 0], -pitch)); c = c.copy(); c[:12] = qrot(q, c[:12].reshape(4, 3)).ravel(); return c

# ---------------------------------------------------------------- shots: main(u) -> 12 bars, extra(u) -> bars or None, look(u, t) -> camera, light, wall
ASK = Typed(['El mejor', 'modelo es'], 8.1, .7, 2.2); ASK2 = Typed(['¿Y este', 'edit?'], 7.7, .5, 2.75)
class Intro:
    enter = (0, 0)
    def n(s, t): return int(sum(t >= x - 1e-6 for x in STABS[:4]))
    def caret(s, t):
        n = s.n(t); x, y = ASK.caret(n); last = max([a for a in STABS if t >= a - 1e-6], default=-1); u = t - last if last > 0 else t; blink = 1. if (u < .30 or t > STABS[4] - .02) else (1. if (u % .5) < .28 else 0.); up = ss(STABS[4] + .02, T0 - .06, t); drop = cl((t - (T0 - .055)) / .05) ** 2; return x, y, blink, kick(u, .06) * .5 * (last > 0), up * (1 - drop), drop
    def main(s, u, t): x, y, blink, pop, up, drop = s.caret(t); h = .92 * ASK.size; b = caret((x, y, 0), h=h * (1 + .45 * pop + .30 * up - .25 * drop), w=.13 * (1 + .5 * pop - .2 * up + .5 * drop), z=.17 + .5 * pop + 2.1 * up); return b.grow(max(blink, 1e-3)) if blink < 1 else b
    def extra(s, u, t): return None
    def look(s, u, t):
        x, y, *_ = s.caret(t); p = ss(0, T0, t) * .12 + .88 * ss(STABS[3] - .05, T0 - .02, t) ** 2; return dict(cam=cam(t, (lerp(0, x - .5, p), lerp(-.1, y, p), 0), lerp(24, 9.5, p) * (1 - .045 * max(kick(t - a, .09) if t >= a - 1e-6 else 0. for a in STABS)), yaw=lerp(-.10, .20, p), pitch=lerp(-.05, -.30, p), roll=lerp(.0, .05, p), sh=0), lights=[key(rad=3.2)], wall=IVORY, tex=ASK.sheet(s.n(t)))
YAT, OAT, SK = (-2.70, .30, .95), (2.30, .30, .95), .205
def opening(u): return spring(u - H + LEAD, 3.7, .46)
def yo_bars(u, at): q = opening(u); return mix(letter_o(at, rot=-1.7 * np.exp(-u / .09) + .10 * ring(u - H)), spark(SK * (1 + .10 * kick(u - H, .09)), at, .42, rot=-.55 * np.exp(-max(u - H, 0) / .11), rad=.085, c1=srgb(IVORY)), q)
class Yo:
    """burst: the twelve bars leave the caret and lock into the O"""
    enter = (.55, 0)
    def main(s, u, t):
        x, y, *_ = SHOTS[-1].caret(T0 - .001); return mix(caret((x, y, 0), h=1.6, w=.15, z=.2), yo_bars(u, OAT), out(u / .10, 3), arc=5.5)
    def extra(s, u, t):
        y = letter_y(YAT); y.pos[:, 2] += 15 * np.exp(-u / .035); y = y.move(k=1 + .07 * ring(u - .03) + .05 * kick(u - H, .07), about=YAT); return Bars.cat(y, hub(SK, OAT, rad=.085, s=cl(opening(u)), c1=srgb(IVORY)), confetti(u, 48, (.9, 0, .8), 3, (IVORY, INK, KRAFT, RUST, IVORY), 1.15))
    def look(s, u, t): return dict(cam=cam(t, (0, .15, 0), swing(u, 8.5, 25.2, .055) - 1.1 * spring(u - H, 4, .6), yaw=swing(u, .55, -.12, .10) + .26 * spring(u - H, 2.6, .7), pitch=swing(u, -.45, -.08, .1), roll=swing(u, .35, -.02, .08) + .05 * spring(u - H, 3, .6)), lights=[key(.25)], wall=CLAY)
class Claude:
    enter = (-.45, .38); at = np.array([0, 2.0, 1.3])
    def main(s, u, t): return spark(.355, s.at, .60, rad=.14, rot=.35 * np.exp(-u / .12) + .20 * u + .5236 * spring(u - H, 3.4, .5), grow=1 + .10 * ring(u) + .13 * kick(u - H, .08), c1=srgb(CLAY))
    def extra(s, u, t): return hub(.355, s.at, .60, rad=.14, c1=srgb(CLAY))
    def look(s, u, t):
        two = bool(MODEL) and u >= H - 1e-6; return dict(cam=cam(t, (0, 0, 0), 24 - .9 * u - 1.0 * kick(u - H, .1), yaw=swing(u, -.75, -.26, .09) + .50 * spring(u - H, 2.8, .7), pitch=swing(u, .5, .10, .09) - .24 * spring(u - H, 2.8, .7), roll=swing(u, -.2, .03)), lights=[key(-.5, .84), light([22, -6, 9], 1.5, (1., .62, .42), .6)], env=ENV * .75, wall=INK, tex=word(MODEL if two else 'CLAUDE', INK, IVORY), warp=slam(u - H if two else u), rough=.5, spec=.04)
class Shot:
    """a word, an object, a colour pair"""
    BASE = dict(yaw=(.7, .16), pitch=(-.25, -.06), roll=(.1, 0), dist=24.3, yaw2=-.32, pitch2=0., push=.9, at=(0, 0, 0), az=0., az2=.5, sun=KEY, power=.90, kw={}, more=None)
    def __init__(s, text, main, bg, fg, extra=None, **look): s.text, s.m, s.bg, s.fg, s.x, s.c = text, main, bg, fg, extra, {**Shot.BASE, **look}; s.enter = (s.c['yaw'][0] - s.c['yaw'][1], s.c['pitch'][0] - s.c['pitch'][1])
    def main(s, u, t): return s.m(u)
    def extra(s, u, t): return s.x(u) if s.x else None
    def look(s, u, t):
        c = s.c; k = spring(u - H, 2.7, .72); d = dict(cam=cam(t, c['at'], c['dist'] - c['push'] * u - .7 * kick(u - H, .09), yaw=swing(u, *c['yaw']) + c['yaw2'] * k, pitch=swing(u, *c['pitch']) + c['pitch2'] * k, roll=swing(u, *c['roll']), **c['kw']), lights=[key(c['az'] + c['az2'] * k, c['power'], pos=c['sun'])], wall=s.bg, tex=word(s.text, s.bg, s.fg), warp=slam(u))
        if c['more']: d.update(c['more'](u))
        return d
def flip(u): return dict(wall=INK, tex=word('DISEÑO', INK, IVORY), warp=slam(u - H, .5)) if u >= H - 1e-6 else {}
def day(u): return H - 1e-6 <= u < Q - 1e-6
def night_look(u):   # night, noon, night, on the three hits of this beat; the light keeps circling like the sun
    a = -.9 + 2.1 * TAU * u / BEAT * .5; d = day(u); bg, fg = (SUN, INK) if d else (NIGHT, IVORY); h = max(x for x in (0, H, Q) if u >= x - 1e-6); return dict(lights=[key(a, 1.0 if d else .82, 1.8, (1., .95, .84) if d else (.66, .78, 1.), np.array([-20., 18., 23.]))], env=ENV if d else np.array([.15, .19, .32]), wall=bg, tex=word('NO DUERMO', bg, fg), warp=slam(u - h, 1.9 if h == 0 else .35))
def tick(u): return clock(u, hand=INK if day(u) else IVORY, mark=RUST if day(u) else CLAY)
SHOTS = {-1: Intro(), 0: Yo(), 1: Claude(),
  2: Shot('PROGRAMO', code, IVORY, INK, yaw=(-.8, -.18), pitch=(.2, -.05), yaw2=.38, az2=-.35),
  3: Shot('CONSTRUYO', cube, SKY, IVORY, yaw=(.85, .20), pitch=(-.4, .08), yaw2=-.42, az2=.3),
  4: Shot('RAZONO', penrose, INK, IVORY, yaw=(0, 0), pitch=(0, 0), yaw2=0, roll=(0, 0), push=0, az=0, az2=0, sun=np.array([-22., 10., 40.]), power=1.05, kw=dict(ortho=7.2)),
  5: Shot('INVESTIGO', lambda u: dna(u)[0], OLIVE, IVORY, lambda u: Bars.cat(*dna(u)[1:]), yaw=(-.7, -.18), pitch=(-.3, .05), yaw2=.40, az=-.2),
  6: Shot('COMPONGO', piano, FIG, INK, yaw=(.6, .28), pitch=(-.9, -.48), roll=(-.1, .05), yaw2=-.52, dist=25.6, at=(0, -.3, 0), az=.35, az2=-.5),
  7: Shot('DISEÑO', wheel, WHITE, INK, yaw=(-.5, -.12), pitch=(.3, -.04), yaw2=.28, pitch2=-.14, more=flip),
  8: Shot('NO DUERMO', lambda u: tick(u)[0], NIGHT, IVORY, lambda u: Bars.cat(*tick(u)[1:]), yaw=(.5, .10), pitch=(-.3, -.12), yaw2=-.2, more=night_look)}

# ---------------------------------------------------------------- beat 9: everything at once (3 x 4 cells of 3.6 units, the clock in the middle)
CELL, GK, FAR = 3.6, .36, 170.                            # name, column, row, background before and after the half beat
CELLS = [('code', -1, 1.5, IVORY, LILAC), ('cube', 0, 1.5, SKY, INK), ('wheel', 1, 1.5, INK, WHITE), ('piano', -1, .5, FIG, SKY), ('clock', 0, .5, NIGHT, OLIVE), ('dna', 1, .5, OLIVE, NIGHT), ('penrose', -1, -.5, STEEL, FIG), ('spark', 0, -.5, IVORY, INK), ('meters', 1, -.5, RUST, STEEL), ('TODO', -1, -1.5, CLAY, IVORY), ('A LA', 0, -1.5, INK, CLAY), ('VEZ', 1, -1.5, KRAFT, IVORY)]
def grid_sheet(turn):
    def make():
        px = 170; c = int(CELL * px); im = Image.new('RGB', (c * 5, c * 6), INK); d = ImageDraw.Draw(im); at = {(x + 2, int(2.5 - y)): (n, (a, b)[turn]) for n, x, y, a, b in CELLS}
        for r in range(6):
            for q in range(5):
                n, bg = at[min(max(q, 1), 3), min(max(r, 1), 4)]; d.rectangle([q * c, r * c, q * c + c, r * c + c], fill=bg)
                if n.isupper() and 1 <= q <= 3 and r == 4: f = heavy(500); b = f.getbbox(n, anchor='ls'); m = Image.new('L', (b[2] - b[0], b[3] - b[1]), 0); ImageDraw.Draw(m).text((-b[0], -b[1]), n, font=f, fill=255, anchor='ls'); m = m.crop(m.getbbox()).resize((int(c * .86), int(c * .82)), Image.LANCZOS); im.paste(INK if sum(int(bg[j:j + 2], 16) for j in (1, 3, 5)) > 420 else IVORY, (q * c + int(c * .07), r * c + int(c * .09)), m)
        return im
    return tex(('grid', turn), make)
class Grid:
    enter = (0, 0)
    def cell(s, n, u):
        c = lambda z: (0, 0, z)
        return dict(code=lambda: code(u, c(.8)), cube=lambda: cube(u, c(3.9)), wheel=lambda: wheel(u, c(.95)), piano=lambda: piano(u, c(0)), dna=lambda: Bars.cat(*dna(u, c(2.6), L=7.6)), penrose=lambda: penrose(u, c(5.4), 1.32).move(q=qmul(qaxis([0, 1, 0], CELL / FAR), qaxis([1, 0, 0], -.5 * CELL / FAR))), spark=lambda: Bars.cat(spark(.34, c(.9), rot=.9 * u + .5236 * spring(u - H, 3.4, .5), c1=srgb(CLAY)), hub(.34, c(.9), c1=srgb(CLAY))), meters=lambda: meters(u))[n]()
    def main(s, u, t): return clock(u + BEAT, (0, 0, .7))[0].move(k=GK, t=(0, .5 * CELL, 0))
    def extra(s, u, t):
        o = [Bars.cat(*clock(u + BEAT, (0, 0, .7))[1:]).move(k=GK, t=(0, .5 * CELL, 0)).set(group=1)]; g = 2; k = GK * (1 + .16 * ring(u - H))
        for n, x, y, *_ in CELLS:
            if n.islower() and n != 'clock': b = s.cell(n, u).move(k=k, t=(x * CELL, y * CELL, 0)); b.group[:] = g; g += 1; o.append(b)
        return Bars.cat(*o)
    def look(s, u, t):
        p = out(u / .34, 4); hgt = lerp(14.4 * GK, 14.75, p) * (1 - .015 * kick(u - H, .08)); D = lerp(24 * GK, FAR, out(u / .2, 2)); return dict(cam=cam(t, (0, lerp(.5 * CELL - 1.95 * GK, 0, p), 0), D, sh=.3, roll=-.10 * np.exp(-u / .12) + .012 * spring(u - H, 3, .5), fov=np.degrees(2 * np.arctan(hgt / 2 / D))), lights=[key(.1, .94)], wall=INK, tex=grid_sheet(int(u >= H - 1e-6)), warp=(0, 0, CELL * 5 / 10.8, CELL * 6 / 14.4, 0))

# ---------------------------------------------------------------- beats 10 and 11: lights out, then the crown
DIM = '#594B43'
def aura_sheet():
    im = sheet(DIM); block(im, 'AURA', -.62, WY, 5.34, 2.75, IVORY); d = ImageDraw.Draw(im); a, w = 1.22, .52; t = np.linspace(0, TAU, 700); x = a * np.cos(t) / (1 + np.sin(t) ** 2) - 2.33; y = 1.45 * a * np.sin(t) * np.cos(t) / (1 + np.sin(t) ** 2) + WY + 1.37; r = w / 2 * PX
    for X, Y in zip((x + 5.4) * PX, (7.2 - y) * PX): d.ellipse([X - r, Y - r, X + r, Y + r], fill=IVORY)   # infinity, dab by dab
    X, Y = (-4.37 + 5.4) * PX, (7.2 - WY - 1.37) * PX; r, w = .36 * PX, .15 * PX; d.rectangle([X - r, Y - w, X + r, Y + w], fill=IVORY); d.rectangle([X - w, Y - r, X + w, Y + r], fill=IVORY); return im
class Aura:
    """the lights go out and the mark is the only lamp in the room"""
    enter = (0, 0); at = np.array([0, 2.0, 1.25]); k = .335
    def main(s, u, t): b = spark(s.k * (1 + .06 * ring(u - H)), s.at, .40, rot=.45 * u - .8 * np.exp(-u / .10) + .5236 * spring(u - H, 3.2, .5), c1=srgb(CLAY)); b.emis[:] = srgb(CLAY) * (.42 + .5 * kick(u - H, .10) + .5 * kick(u, .08)); return b
    def extra(s, u, t): return hub(s.k, s.at, .40, c1=srgb(CLAY), emis=srgb('#FFC79A') * (.9 + .8 * kick(u - H, .10)))
    def look(s, u, t):
        k = 1 + .8 * kick(u - H, .12) + .8 * kick(u, .10); z = 4.3 - 1.1 * spring(u - H, 3, .6) - 1.2 * np.exp(-u / .08); return dict(cam=cam(t, (0, 0, 0), 24.2 - 1.0 * u - .9 * kick(u - H, .09), yaw=.10 * np.exp(-u / .1) - .08 + .16 * spring(u - H, 2.5, .7), pitch=-.06), lights=[light(s.at + [0, 0, z - s.at[2]], .28, (1., .55, .33), 1.5 * k), light((0, -4.6, 5.2), 1., (1., .70, .52), .55 * k)], env=(.010, .010, .016), wall=DIM, tex=tex('aura', aura_sheet), warp=slam(u, 1.2), strip=.25, rough=.6, spec=.02)
class Crown:
    """same object, new point of view: the spark was a crown seen from above"""
    enter = (0, 0)
    def parts(s, u): return [p.move(q=qaxis([0, 0, 1], 1.2 * u + .5236 * spring(u - H, 3, .5))) for p in crown(rise=spring(u - .03, 5, .6), tips=spring(u - H + LEAD, 5, .45) if u > H - LEAD else .001)]
    def main(s, u, t): return s.parts(u)[0]
    def extra(s, u, t): return Bars.cat(*s.parts(u)[1:])
    def look(s, u, t): # the floor text is drawn at twice the size and halved by the warp, to stay sharp up close
        p = out(u / .20, 3); k = spring(u - H, 2.6, .7); return dict(cam=cam(t, (0, lerp(0, -.75, p), lerp(0, 1.15, p)), lerp(23, 17.6, p) - .9 * u - .5 * kick(u - H, .09), yaw=lerp(0, -.09, p) + .18 * k, pitch=-lerp(0, 1.15, p) + .07 * k, roll=.12 * np.exp(-u / .1)), lights=[key(.2, 1.0, 2.2, (1, .94, .86), np.array([-13., 1., 22.])), light((11, 15, 9), 1.6, (1., .60, .38), .9)], env=ENV * .6, wall=INK, tex=tex('floor', lambda: block(sheet(INK), 'CLAUDE', -5.25, -3.6, 10.5, 6.6, IVORY)), warp=(0, -4.18, .485, .47, 0), rough=.38, spec=.05, strip=.9)

# ---------------------------------------------------------------- beats 12 and 13: the last question
class Question:
    """the track hits at 0, 1/2 and 3/4 of this beat: three words"""
    enter = (0, 0)
    def n(s, u): return int(sum(u >= h - 1e-6 for h in (0, H, Q)))
    def main(s, u, t): n = s.n(u); x, y = ASK2.caret(n); pop = kick(u - max(h for h in (0, H, Q) if u >= h - 1e-6), .06) * .5; up = ss(.86 * BEAT, BEAT - .03, u); return caret((x, y, 0), h=.92 * ASK2.size * (1 + .4 * pop + .25 * up), w=.16 * (1 + .5 * pop - .2 * up), z=.17 + .5 * pop + 1.8 * up)
    def extra(s, u, t): return None
    def look(s, u, t): p = u / BEAT; return dict(cam=cam(t, (lerp(-.3, .1, p), lerp(.2, -.1, p), 0), 23.6 - 1.4 * p - 1.6 * ss(.8, 1, p), yaw=lerp(-.14, .10, p), pitch=lerp(.0, -.14, p), roll=lerp(-.02, .02, p), sh=.35), lights=[key(rad=3.)], wall=IVORY, tex=ASK2.sheet(s.n(u)))
LAST = K(14) - K(13)
YB, OB = (-2.70, -1.45, .95), (2.30, -1.45, .95)
def last_sheet(sign):
    im = sheet(CLAY); block(im, 'TAMBIÉN', WX, 4.0, WW, 1.95, INK)
    if sign: t = 'Claude' + (' ' + MODEL.title() if MODEL else ''); f = book(1000); z = min(1.75, 8.3 / f.getlength(t) * 1000); ImageDraw.Draw(im).text((5.4 * PX, (7.2 + 5.95) * PX), t, font=book(int(z * PX)), fill=IVORY, anchor='ms')
    return im
class Final:
    """TAMBIEN YO; the O opens into the mark and signs, then the crown lands on it on the last beat"""
    enter = (-.6, .47)
    def main(s, u, t): return yo_bars(u, OB).move(k=1 - .06 * ring(u - LAST, 7, .06), about=OB)
    def extra(s, u, t):
        y = letter_y(YB); y.pos[:, 2] += 14 * np.exp(-u / .035); y = y.move(k=1 + .06 * ring(u - .03) + .05 * kick(u - H, .07), about=YB); v = u - LAST; fall = cl(-v / .16) ** 1.6 * 9 if v < 0 else .42 * np.abs(np.sin(TAU * 2.6 * v)) * np.exp(-v / .07)
        c = Bars.cat(*crown(1.95, 2.55, col=SUN, pearl=INK)).move(k=.50, q=qmul(qaxis([0, 0, 1], -.20 + .10 * ring(v, 4, .12) - .09 * ring(v - BEAT / 2, 4.5, .10)), qmul(qaxis([1, 0, 0], -np.pi / 2 + .40), qaxis([0, 0, 1], .3 + 1.2 * u)))).move(t=(2.55, .72 + fall, 1.35)); c.group[:] = 2
        if v < -.17: c = c.grow(1e-5)
        f = confetti(max(v, 0), 80, (1.9, .9, 1.4), 11, (IVORY, INK, SKY, OLIVE, FIG, KRAFT, LILAC, SUN), 1.05); f = f if v > 0 else f.grow(1e-5); f.group[:] = 3; return Bars.cat(y, hub(SK, OB, rad=.085, s=cl(opening(u)), c1=srgb(IVORY)), c, f)
    def look(s, u, t): v = u - LAST; return dict(cam=cam(t, (0, 0, 0), swing(u, 9, 24.9, .055) - .5 * spring(u - H, 4, .6) - .4 * u, yaw=swing(u, -.5, .10, .10) - .16 * spring(u - H, 2.6, .7), pitch=swing(u, .4, -.07, .1), roll=swing(u, -.3, .015, .08) - .03 * spring(u - H, 3, .6)), lights=[key(.2)], wall=CLAY, tex=tex(('last', u >= H - 1e-6), lambda: last_sheet(u >= H - 1e-6)), warp=(0, 0, 1, 1, 0) if u >= H - 1e-6 else (0, -5.95 * 1.6 * np.exp(-u / .045), 1, 1 + 1.6 * np.exp(-u / .045), 0))
SHOTS.update({9: Grid(), 10: Aura(), 11: Crown(), 12: Question(), 13: Final()})

# ---------------------------------------------------------------- timeline
START = {-1: 0., **{k: K(k) for k in range(14)}}; END = {k: START.get(k + 1, FRAMES / FPS) for k in START}
SHUTTER = .98 / FPS                           # a full frame: smooth, heavy blur that never reaches into the next hit
IN, OUT = .10, .10                            # the bars are already on their way before each beat and land just after it
HALF = {k: K(k + .5) - START[k] for k in range(14)}; THREE = {k: K(k + .75) - START[k] for k in range(14)}
def play(k, what, *a):
    """call a method of shot k with the half and three quarter beats set to its own frames"""
    global H, Q; H, Q = HALF.get(k, BEAT / 2), THREE.get(k, BEAT * .75); return getattr(SHOTS[k], what)(*a)
def shot_at(t): return max(k for k in START if t >= START[k] - 1e-6)
def leaving(k, u): return cl((u - (END[k] - START[k] - OUT)) / OUT) if 0 <= k <= 10 else 0.
def bars_at(k, t):
    u = t - START[k]; m = play(k, 'main', u, t); arc = .3 if k == 4 else 1.6; q = leaving(k, u)
    if 1 <= k <= 11 and u < IN: m = mix(play(k - 1, 'main', u + START[k] - START[k - 1], t), m, lerp(.30, 1, out(u / IN, 3)), arc=arc)
    elif q > 0: m = mix(m, play(k + 1, 'main', 0, END[k]), .30 * q ** 2.4, arc=arc)
    m.group[:] = 0; x = play(k, 'extra', u, t)
    if x is None: return m
    if x.group.max() == 0: x.group[:] = 1
    return Bars.cat(m, x)
def state(t, k=None):
    k = shot_at(t) if k is None else k; t = min(max(t, START[k]), END[k] - 1e-5); u = t - START[k]; d = dict(env=ENV, env2=None, strip=.8, wall=IVORY, tex=None, warp=(0, 0, 1, 1, 0), rough=.7, spec=0., metal=0., paper=1.); d.update(play(k, 'look', u, t)); c = d.pop('cam'); l = d.pop('lights'); q = leaving(k, u)
    if q > 0: e = SHOTS[k + 1].enter; c = whip(c, -.5 * e[0] * q ** 2.6, -.5 * e[1] * q ** 2.6)   # leave in the direction the next shot arrives from
    return State(bars_at(k, t), c, l, **d)
def frame_state(f):
    """state function for one frame, frozen inside its own shot so nothing blurs across a cut"""
    t = f / FPS; k = shot_at(t + 1e-4); return (lambda x: state(x, k)), t
