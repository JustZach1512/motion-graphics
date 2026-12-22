"""render.py - builds the tracer, renders every frame in parallel, grades, encodes and adds the song.

  python render.py --audio song.mp4 --out claude-edit.mp4            full quality, 1080 x 1440, 60 fps
  python render.py --sheet sheet.png --size 270x360 --frames 100:200:4   contact sheet for a quick look
Rendered frames are cached (linear half floats) in --cache, so a stopped run continues where it was."""
import argparse, os, subprocess, sys, time
os.environ.setdefault('OMP_NUM_THREADS', '1')
from multiprocessing import Pool
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__))
def build():
    lib = os.environ.setdefault('PT_LIB', os.path.join(HERE, 'libpt.so')); src = os.path.join(HERE, 'pt.cpp')
    if not os.path.exists(lib) or os.path.getmtime(lib) < os.path.getmtime(src): subprocess.check_call(['g++', '-O3', '-march=native', '-ffast-math', '-fno-finite-math-only', '-shared', '-fPIC', '-o', lib, src])
def samples(f, spp):
    """twice the samples where things move fast: around every cut and half beat"""
    import edit; t = f / edit.FPS; k = edit.shot_at(t + 1e-4); u = t - edit.START[k]; h = u - edit.HALF.get(k, 9); return spp * (2 if k >= 0 and (u < .13 or -.03 < h < .11 or edit.leaving(k, u) > 0) else 1)
def trace(a):
    import edit, engine, post
    f, w, h, spp, cache = a; p = os.path.join(cache, f'{f:04d}.npy') if cache else None
    if p and os.path.exists(p): return f, None
    if not hasattr(trace, 'r'): trace.r = engine.Renderer(w, h, spp=spp)
    trace.r.spp = samples(f, spp)
    st, t = edit.frame_state(f); ti = post.impact_time(f); im = trace.r.render(st, t if ti is None else ti, edit.SHUTTER if ti is None else 0, seed=f)
    if not p: return f, post.grade(im, f)
    np.save(p + '.tmp.npy', im.astype(np.float16)); os.replace(p + '.tmp.npy', p); return f, None
def finish(a): import post; f, cache = a; return post.grade(np.load(os.path.join(cache, f'{f:04d}.npy')), f).tobytes()
if __name__ == '__main__':
    p = argparse.ArgumentParser(); p.add_argument('--audio'); p.add_argument('--out', default='claude-edit.mp4'); p.add_argument('--size', default='1080x1440'); p.add_argument('--spp', type=int, default=8); p.add_argument('--workers', type=int, default=os.cpu_count()); p.add_argument('--frames', default='0:594'); p.add_argument('--cache', default=os.path.join(HERE, 'cache')); p.add_argument('--sheet'); p.add_argument('--cols', type=int, default=8); p.add_argument('--crf', default='15'); p.add_argument('--trace-only', action='store_true'); o = p.parse_args()
    w, h = map(int, o.size.split('x')); fr = []
    for q in o.frames.split(','): q = q.split(':'); fr += range(*map(int, q)) if len(q) > 1 else [int(q[0])]
    build(); t0 = time.time()
    with Pool(o.workers) as P:
        if o.sheet:
            from PIL import Image, ImageDraw; import edit; im = Image.new('RGB', (o.cols * w, -(-len(fr) // o.cols) * h)); r = dict(P.imap_unordered(trace, [(f, w, h, o.spp, None) for f in fr]))
            for i, f in enumerate(fr): j = Image.fromarray(r[f]); ImageDraw.Draw(j).text((4, 3), f'{f}  beat {(f / 60 - edit.T0) / edit.BEAT:.2f}', fill=(255, 50, 50)); im.paste(j, (i % o.cols * w, i // o.cols * h))
            im.save(o.sheet); print(len(fr), 'frames', round(time.time() - t0, 1), 's'); sys.exit()
        os.makedirs(o.cache, exist_ok=True)
        for i, (f, _) in enumerate(P.imap_unordered(trace, [(f, w, h, o.spp, o.cache) for f in fr])):
            if i % 20 == 19: print(f'{i + 1}/{len(fr)}  {time.time() - t0:.0f} s', flush=True)
        if o.trace_only: sys.exit()
        c = ['ffmpeg', '-y', '-v', 'error', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', o.size, '-r', '60', '-i', '-'] + (['-i', o.audio, '-map', '0:v', '-map', '1:a', '-c:a', 'copy'] if o.audio else []) + ['-vf', 'scale=out_color_matrix=bt709:out_range=tv,format=yuv420p', '-c:v', 'libx264', '-preset', 'slow', '-crf', o.crf, '-colorspace', 'bt709', '-color_primaries', 'bt709', '-color_trc', 'bt709', '-color_range', 'tv', '-movflags', '+faststart', o.out]
        e = subprocess.Popen(c, stdin=subprocess.PIPE)
        for b in P.imap(finish, [(f, o.cache) for f in fr], chunksize=2): e.stdin.write(b)
        e.stdin.close(); assert e.wait() == 0; print(o.out, round(time.time() - t0), 's')
