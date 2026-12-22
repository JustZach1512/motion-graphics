"""engine.py - Python side of the renderer: bars, cameras, textures, denoiser.

A frame is described by plain arrays (see Bars). `render` samples the scene at many instants inside the
shutter, hands everything to pt.cpp and denoises the result with Intel Open Image Denoise if it is installed.
World units: the wall is z = 0, x right, y up, z towards the viewer. 10.8 x 14.4 units fill the frame."""
import ctypes as C, os, glob, sys
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
F = np.float32
def fp(a): return a.ctypes.data_as(C.POINTER(C.c_float))
def ip(a): return a.ctypes.data_as(C.POINTER(C.c_int))

def lib(path=None):
    path = path or os.environ.get('PT_LIB', os.path.join(HERE, 'libpt.so'))
    return C.CDLL(path)

# ---------------------------------------------------------------- colour
def srgb(h):
    """'#rrggbb' -> linear rgb"""
    if not isinstance(h, str): return np.asarray(h, F)
    v = np.array([int(h[i:i + 2], 16) for i in (1, 3, 5)]) / 255
    return np.where(v <= .04045, v / 12.92, ((v + .055) / 1.055) ** 2.4).astype(F)

# ---------------------------------------------------------------- rotations (quaternions w, x, y, z; local -> world)
def qmul(a, b):
    a, b = np.broadcast_arrays(np.asarray(a, float), np.asarray(b, float)); w1, x1, y1, z1 = np.moveaxis(a, -1, 0); w2, x2, y2, z2 = np.moveaxis(b, -1, 0)
    return np.stack([w1*w2-x1*x2-y1*y2-z1*z2, w1*x2+x1*w2+y1*z2-z1*y2, w1*y2-x1*z2+y1*w2+z1*x2, w1*z2+x1*y2-y1*x2+z1*w2], -1)
def qaxis(axis, ang):
    ax = np.asarray(axis, float); ax = ax / np.linalg.norm(ax, axis=-1, keepdims=True); a = np.asarray(ang, float)[..., None] / 2
    return np.concatenate([np.cos(a), np.sin(a) * ax], -1)
def qrot(q, v):
    q = np.asarray(q, float); v = np.asarray(v, float); u = q[..., 1:]; w = q[..., :1]; t = 2 * np.cross(np.broadcast_to(u, np.broadcast_shapes(u.shape, v.shape)), v); return v + w * t + np.cross(np.broadcast_to(u, t.shape), t)
def qmat(q):  # rows = local axes in world space (world -> local)
    w, x, y, z = np.moveaxis(q / np.linalg.norm(q, axis=-1, keepdims=True), -1, 0)
    R = np.stack([1-2*(y*y+z*z), 2*(x*y+w*z), 2*(x*z-w*y), 2*(x*y-w*z), 1-2*(x*x+z*z), 2*(y*z+w*x), 2*(x*z+w*y), 2*(y*z-w*x), 1-2*(x*x+y*y)], -1)
    return R.reshape(R.shape[:-1] + (3, 3))
def qframe(d, up=(0, 0, 1)):
    """rotation whose x axis is d and whose z axis is as close as possible to `up`"""
    d = np.asarray(d, float); d = d / np.linalg.norm(d, axis=-1, keepdims=True); up = np.broadcast_to(np.asarray(up, float), d.shape); y = np.cross(up, d); n = np.linalg.norm(y, axis=-1, keepdims=True)
    y = np.where(n > 1e-6, y / np.maximum(n, 1e-9), np.cross(np.broadcast_to([0., 1., 0.], d.shape), d)); y = y / np.linalg.norm(y, axis=-1, keepdims=True); z = np.cross(d, y); m = np.stack([d, y, z], -1)
    from_m = []
    for M in m.reshape(-1, 3, 3):
        t = np.trace(M)
        if t > 0: s = np.sqrt(t + 1) * 2; q = [s / 4, (M[2, 1] - M[1, 2]) / s, (M[0, 2] - M[2, 0]) / s, (M[1, 0] - M[0, 1]) / s]
        else:
            i = int(np.argmax(np.diag(M))); j, k = (i + 1) % 3, (i + 2) % 3; s = np.sqrt(max(1e-12, 1 + M[i, i] - M[j, j] - M[k, k])) * 2; q = [0.] * 4; q[0] = (M[k, j] - M[j, k]) / s; q[1 + i] = s / 4; q[1 + j] = (M[j, i] + M[i, j]) / s; q[1 + k] = (M[k, i] + M[i, k]) / s
        from_m.append(q)
    return np.array(from_m).reshape(d.shape[:-1] + (4,))
def slerp(a, b, t):
    t = np.asarray(t, float)[..., None]; dt = (a * b).sum(-1, keepdims=True); b = np.where(dt < 0, -b, b); dt = np.clip(np.abs(dt), 0, 1); th = np.arccos(dt); s = np.sin(th)
    q = np.where(s > 1e-4, (np.sin((1 - t) * th) * a + np.sin(t * th) * b) / np.maximum(s, 1e-6), (1 - t) * a + t * b); return q / np.linalg.norm(q, axis=-1, keepdims=True)

# ---------------------------------------------------------------- bars
BAR, RING, DISC = 0, 1, 2
class Bars:
    """n primitives. half = (length/2, width/2, depth/2); w0/w1 = half width at each end (bars), w0 = half band (rings)."""
    K = dict(pos=3, quat=4, half=3, w0=1, w1=1, rad=1, c1=3, c2=3, split=1, rough=1, metal=1, emis=3, type=1, tex=1, group=1)
    def __init__(s, n, **kw):
        d = dict(pos=0, quat=[1, 0, 0, 0], half=.5, w0=None, w1=None, rad=.1, c1=srgb('#D97757'), c2=0, split=-2, rough=.42, metal=0, emis=0, type=0, tex=-1, group=0); d.update(kw); s.n = n
        for k, m in s.K.items():
            v = d[k]
            if v is None: continue
            v = np.asarray(v, float); setattr(s, k, np.array(np.broadcast_to(v if m > 1 else v, (n, m) if m > 1 else (n,)), float))
        if d['w0'] is None: s.w0 = s.half[:, 1].copy()
        if d['w1'] is None: s.w1 = s.w0.copy()
        s.half[:, 1] = np.where(s.type == 0, np.maximum(s.w0, s.w1), s.half[:, 0])
    def copy(s): return s.take(np.arange(s.n))
    def take(s, idx):
        o = Bars.__new__(Bars); idx = np.arange(s.n)[idx]; o.n = len(idx)
        for k in s.K: setattr(o, k, getattr(s, k)[idx].copy())
        return o
    def set(s, **kw):
        for k, v in kw.items(): getattr(s, k)[...] = v
        return s
    @staticmethod
    def cat(*bs):
        bs = [b for b in bs if b is not None and b.n]; o = Bars.__new__(Bars); o.n = sum(b.n for b in bs)
        for k in Bars.K: setattr(o, k, np.concatenate([getattr(b, k) for b in bs]))
        return o
    def move(s, t=(0, 0, 0), q=None, k=1., about=(0, 0, 0)):
        """scale k, rotate q about a point, then translate"""
        o = s.copy(); c = np.asarray(about, float); p = (o.pos - c) * k
        if q is not None: p = qrot(q, p); o.quat = qmul(q, o.quat)
        o.pos = p + c + np.asarray(t, float); o.half = o.half * k; o.w0 = o.w0 * k; o.w1 = o.w1 * k; o.rad = o.rad * k; return o
    def grow(s, k):
        """scale each primitive about its own centre (k scalar or per primitive)"""
        o = s.copy(); k = np.broadcast_to(np.asarray(k, float), (s.n,)); o.half = o.half * k[:, None]; o.w0 = o.w0 * k; o.w1 = o.w1 * k; o.rad = o.rad * k; return o
def seg(a, b, w, d=None, up=(0, 0, 1), w1=None, **kw):
    """bars between points a and b (n, 3); w half width, d half depth"""
    a = np.atleast_2d(np.asarray(a, float)); b = np.atleast_2d(np.asarray(b, float)); a, b = np.broadcast_arrays(a, b); v = b - a; L = np.linalg.norm(v, axis=-1); n = len(L); w = np.broadcast_to(np.asarray(w, float), (n,)); d = w if d is None else np.broadcast_to(np.asarray(d, float), (n,))
    return Bars(n, pos=(a + b) / 2, quat=qframe(np.where(L[:, None] > 1e-6, v, [1., 0, 0]), up), half=np.stack([np.maximum(L / 2, 1e-4), w, d], -1), w0=w, w1=w if w1 is None else w1, **kw)
def mix(a, b, w, arc=0, spin=0, axis=None):
    """per-bar morph a -> b. w in 0..1 per bar; arc lifts bars towards the viewer half way; spin adds whole tumbles"""
    w = np.broadcast_to(np.asarray(w, float), (a.n,)); o = b.copy(); v = np.clip(w, 0, 1); W = v[:, None]   # only position and rotation may overshoot
    o.pos = a.pos * (1 - w[:, None]) + b.pos * w[:, None]
    for k in ('half', 'c1', 'c2', 'emis'): setattr(o, k, getattr(a, k) * (1 - W) + getattr(b, k) * W)
    for k in ('w0', 'w1', 'rad', 'rough', 'metal'): setattr(o, k, getattr(a, k) * (1 - v) + getattr(b, k) * v)
    o.quat = slerp(a.quat, b.quat, w); h = 4 * v * (1 - v); o.pos[:, 2] += np.asarray(arc) * h
    if np.any(np.asarray(spin) != 0): o.quat = qmul(qaxis(np.broadcast_to(axis if axis is not None else [0., 0, 1], (a.n, 3)), np.asarray(spin) * 2 * np.pi * w * np.ones(a.n)), o.quat)
    return o

# ---------------------------------------------------------------- camera, light, wall
def camera(eye, at=(0, 0, 0), fov=33.4, roll=0., ortho=0., focus=None, lens=0.):
    eye = np.asarray(eye, float); at = np.asarray(at, float); f = at - eye; D = np.linalg.norm(f); f = f / D; r = np.cross(f, [0, 1, 0.]) if abs(f[1]) < .999 else np.array([1., 0, 0]); r = r / np.linalg.norm(r); u = np.cross(r, f); c, s = np.cos(roll), np.sin(roll); r, u = r * c + u * s, u * c - r * s
    return np.concatenate([eye, f, r, u, [np.tan(np.radians(fov) / 2), ortho, D if focus is None else focus, lens]]).astype(F)
def orbit(at, dist, yaw=0., pitch=0., **kw):
    """camera around `at`; yaw to the right, pitch up (radians). yaw = pitch = 0 looks straight at the wall"""
    at = np.asarray(at, float); return camera(at + dist * np.array([np.sin(yaw) * np.cos(pitch), np.sin(pitch), np.cos(yaw) * np.cos(pitch)]), at, **kw)
def light(pos, rad, col=(1, 1, 1), power=1.):
    pos = np.asarray(pos, float); return np.concatenate([pos, [rad], np.asarray(col, float) * power, [np.linalg.norm(pos)]]).astype(F)

class State:
    """everything visible at one instant"""
    def __init__(s, bars, cam, lights, env=(.3, .3, .3), env2=None, strip=.5, wall='#F2EDE3', tex=None, warp=(0, 0, 1, 1, 0), rough=.7, spec=.02, metal=0., paper=1., on=1):
        s.bars, s.cam, s.lights, s.strip = bars, cam, lights, strip; s.env = np.asarray(env, F); s.env2 = s.env if env2 is None else np.asarray(env2, F); s.wall = srgb(wall); s.tex, s.warp, s.rough, s.spec, s.metal, s.paper, s.on = tex, warp, rough, spec, metal, paper, on

class OIDN:
    def __init__(s, threads=1, quality=6):
        s.ok = False
        try:
            import importlib.util as iu; sp = iu.find_spec('pyoidn'); L = glob.glob(os.path.join(os.path.dirname(sp.origin), 'oidn', 'lib', 'libOpenImageDenoise.so.2'))[0]; o = s.o = C.CDLL(L)
        except Exception as e: print('no denoiser:', e, file=sys.stderr); return
        P = C.c_void_p; o.oidnNewDevice.restype = P; o.oidnNewFilter.restype = P; o.oidnNewDevice.argtypes = [C.c_int]; o.oidnNewFilter.argtypes = [P, C.c_char_p]
        o.oidnSetDeviceInt.argtypes = [P, C.c_char_p, C.c_int]; o.oidnCommitDevice.argtypes = [P]; o.oidnSetFilterBool.argtypes = [P, C.c_char_p, C.c_bool]; o.oidnSetFilterInt.argtypes = [P, C.c_char_p, C.c_int]; o.oidnCommitFilter.argtypes = [P]; o.oidnExecuteFilter.argtypes = [P]; o.oidnGetDeviceError.argtypes = [P, C.POINTER(C.c_char_p)]
        o.oidnSetSharedFilterImage.argtypes = [P, C.c_char_p, P, C.c_int] + [C.c_size_t] * 5
        s.d = o.oidnNewDevice(1); o.oidnSetDeviceInt(s.d, b'numThreads', threads); o.oidnCommitDevice(s.d); s.q = quality; s.key = None; s.ok = True
    def __call__(s, rgb, alb, nrm):
        """albedo and normals are filtered first, so blurred lettering comes out smooth; then the colour, guided by them"""
        if not s.ok: return rgb
        h, w = rgb.shape[:2]; o = s.o
        if s.key != (w, h):
            s.buf = [np.empty((h, w, 3), F) for _ in range(4)]; s.f = []; img = dict(zip((b'color', b'albedo', b'normal', b'output'), s.buf))
            for ins, dst in (((b'albedo',), b'albedo'), ((b'normal',), b'normal'), ((b'color', b'albedo', b'normal'), b'output')):
                f = o.oidnNewFilter(s.d, b'RT'); s.f.append(f)
                for n in ins: o.oidnSetSharedFilterImage(f, n, img[n].ctypes.data, 3, w, h, 0, 0, 0)
                o.oidnSetSharedFilterImage(f, b'output', img[dst].ctypes.data, 3, w, h, 0, 0, 0); o.oidnSetFilterInt(f, b'quality', s.q)
                if dst == b'output': o.oidnSetFilterBool(f, b'hdr', True); o.oidnSetFilterBool(f, b'cleanAux', True)
                o.oidnCommitFilter(f)
            s.key = (w, h)
        for b, a in zip(s.buf, (rgb, alb, nrm)): b[...] = a
        for f in s.f: o.oidnExecuteFilter(f)
        m = C.c_char_p()
        if o.oidnGetDeviceError(s.d, C.byref(m)): raise RuntimeError(m.value)
        return s.buf[3].copy()

class Renderer:
    def __init__(s, w, h, spp=16, sub=32, denoise=6, libpath=None, threads=1):
        s.w, s.h, s.spp, s.sub = w, h, spp, sub; s.l = lib(libpath); s.dn = OIDN(threads, denoise) if denoise else None
    def render(s, state, t, shutter, seed=0):
        """state: function of time -> State"""
        S = s.sub if shutter > 0 else 1; ts = [t + shutter * (i + .5) / S for i in range(S)] if shutter > 0 else [t]; st = [state(x) for x in ts]; m = st[len(st) // 2]; b = m.bars; n = b.n
        assert all(x.bars.n == n for x in st), 'bar count changes inside the shutter'
        i32 = lambda a: np.ascontiguousarray(a, np.int32); f32 = lambda a: np.ascontiguousarray(a, F)
        pos = f32(np.stack([x.bars.pos for x in st])); rot = f32(np.stack([qmat(x.bars.quat) for x in st])); cam = f32(np.stack([x.cam for x in st])); lights = f32(np.stack(m.lights)) if m.lights else np.zeros((1, 8), F)
        texs = [m.tex] if m.tex is not None else []; wt = 0 if texs else -1
        A = np.zeros(6, F)
        if m.tex is not None: # warp = (cx, cy, sx, sy, rot): the printed sheet (10.8 x 14.4 units) moved, scaled and turned on the wall
            cx, cy, sx, sy, r = m.warp; c, q = np.cos(-r), np.sin(-r); W, H = 10.8 * sx, 14.4 * sy; A[:] = [c / W, -q / W, .5 - (c * cx - q * cy) / W, -q / H, -c / H, .5 + (q * cx + c * cy) / H]
        wall = f32([m.on, wt, *A, *m.wall, m.rough, m.spec, m.metal, m.paper]); env = f32([*m.env, *m.env2, m.strip])
        P = C.POINTER(C.c_uint8); tp = (P * max(1, len(texs)))(*[x.ctypes.data_as(P) for x in texs]); tw = i32([x.shape[1] for x in texs] or [0]); th = i32([x.shape[0] for x in texs] or [0])
        rgb, alb, nrm = (np.zeros((s.h, s.w, 3), F) for _ in range(3)); g = lambda k: f32(getattr(b, k))
        a = [i32(b.type), i32(b.tex), i32(b.group), g('half'), g('w0'), g('w1'), g('rad'), g('c1'), g('c2'), g('split'), g('rough'), g('metal'), g('emis')]
        r = s.l.pt_render(s.w, s.h, 0, s.h, s.spp, S, n, *[ip(x) for x in a[:3]], *[fp(x) for x in a[3:]], fp(pos), fp(rot), fp(cam), len(m.lights), fp(lights), fp(env), fp(wall), len(texs), tp, ip(tw), ip(th), C.c_uint32(seed), fp(rgb), fp(alb), fp(nrm))
        if r: raise RuntimeError('too many groups')
        return s.dn(rgb, alb, nrm) if s.dn else rgb
