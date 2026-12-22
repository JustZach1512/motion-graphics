"""post.py - what happens to a rendered frame: impact frames, lens kicks, bloom, tone curve, grain."""
import numpy as np, cv2
from edit import *

BEATS = [(START[k], 1. if k in (0, 4, 8, 12, 13) else .7) for k in range(14)] + [(START[k] + HALF[k], .38) for k in range(14)] + [(K(14), 1.)]
def beat_kick(t, tau=.055): return max([a * np.exp(-(t - b) / tau) for b, a in BEATS if t >= b - 1e-6], default=0.)
IMPACT = {round(START[k] * FPS) + i: (k, bool(i)) for k in (0, 13) for i in (0, 1)}   # YO, both times: two frames in three flat inks, positive then negative
def impact_time(f): return START[IMPACT[f][0]] + .20 if f in IMPACT else None
def zoom(img, k):
    h, w = img.shape[:2]; return cv2.warpAffine(img, np.float32([[k, 0, (1 - k) * w / 2], [0, k, (1 - k) * h / 2]]), (w, h), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_REFLECT)
def encode(x): return np.where(x <= .0031308, 12.92 * x, 1.055 * np.power(np.maximum(x, 1e-6), 1 / 2.4) - .055)
def shoulder(x, a=.72): return np.where(x < a, x, a + (1 - a) * (1 - np.exp(-(x - a) / (1 - a))))
def grade(lin, f):
    """linear rgb float -> 8 bit"""
    t = f / FPS; k = shot_at(t + 1e-4); u = t - START[k]; h, w = lin.shape[:2]; z = h / 1440; x = lin.astype(np.float32)
    if f in IMPACT:
        l = x @ np.float32([.2126, .7152, .0722]); m = np.clip((x.min(-1) - .30) * 6, 0, 1)[..., None]; d = np.clip((.026 - l) * 150, 0, 1)[..., None] * (1 - m); bg, fg = (srgb(IVORY), srgb(INK)) if IMPACT[f][1] else (srgb(INK), srgb(IVORY)); return (encode((bg * (1 - m) + fg * m) * (1 - d) + srgb(CLAY) * d) * 255 + .5).clip(0, 255).astype(np.uint8)
    e = beat_kick(t) if k >= 0 else 0.
    if e > .03: x = np.stack([zoom(x[..., 0], 1 + .0075 * e), x[..., 1], zoom(x[..., 2], 1 - .0055 * e)], -1)   # colour fringes for a few frames
    glow = k == 10; s = cv2.resize(x, (w // 4, h // 4), interpolation=cv2.INTER_AREA); hi = np.maximum(s - (.55 if glow else .92), 0); hi = np.minimum(hi, 4.)
    b1 = cv2.GaussianBlur(hi, (0, 0), 5 * z); b2 = cv2.GaussianBlur(hi, (0, 0), 22 * z); x = x + cv2.resize(b1, (w, h)) * (.30 if glow else .22) + cv2.resize(b2, (w, h)) * (.42 if glow else .16)
    flash = .9 * np.exp(-(t - K(14)) / .045) if t >= K(14) - 1e-6 else 0.; flash = max(flash, .55 * np.exp(-(u - 2 / FPS) / .04) if k == 0 else 0.); x = x * (1 + 1.5 * flash) + .06 * flash   # a burst of exposure
    yy, xx = np.mgrid[0:h, 0:w].astype(np.float32); r = ((xx / w - .5) ** 2 + (yy / h - .5) ** 2) * 2; x = x * (1 - (.30 if glow else .16) * r)[..., None]
    y = encode(shoulder(np.maximum(x, 0))); g = np.random.default_rng(f).normal(0, 1, (h, w)).astype(np.float32); g = cv2.GaussianBlur(g, (0, 0), .7 * max(z, .3)); y = y + (g * .011)[..., None]
    return (y * 255 + np.random.default_rng(f + 9999).random((h, w, 1))).clip(0, 255).astype(np.uint8)
