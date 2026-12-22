// pt.cpp - a small CPU path tracer written for this edit.
// Scene: rounded, tapered bars (plus rings and discs) in front of one infinite printed wall (z = 0).
// Light: jittered point lights (soft shadows) + a dome, up to 3 bounces, GGX coat, depth of field, true motion blur
// (every sample picks its own instant inside the shutter). Bars are tested 16 at a time with AVX-512.
// Units: a surface facing a light of colour 1 returns exactly its own albedo, so brand colours survive lighting.
#include <immintrin.h>
#include <cmath>
#include <cstdint>
#include <cstring>
#include <vector>
#include <algorithm>
struct V { float x, y, z; };
static inline V operator+(V a, V b) { return {a.x + b.x, a.y + b.y, a.z + b.z}; }
static inline V operator-(V a, V b) { return {a.x - b.x, a.y - b.y, a.z - b.z}; }
static inline V operator*(V a, float s) { return {a.x * s, a.y * s, a.z * s}; }
static inline V operator*(V a, V b) { return {a.x * b.x, a.y * b.y, a.z * b.z}; }
static inline float dot(V a, V b) { return a.x * b.x + a.y * b.y + a.z * b.z; }
static inline V cross(V a, V b) { return {a.y * b.z - a.z * b.y, a.z * b.x - a.x * b.z, a.x * b.y - a.y * b.x}; }
static inline V norm(V a) { return a * (1.f / std::sqrt(dot(a, a) + 1e-20f)); }
static inline float clamp01(float x) { return x < 0 ? 0 : x > 1 ? 1 : x; }
static inline float lum(V c) { return .2126f * c.x + .7152f * c.y + .0722f * c.z; }
static inline void basis(V n, V &a, V &b) { float s = n.z >= 0 ? 1.f : -1.f, k = -1.f / (s + n.z), m = n.x * n.y * k; a = {1 + s * n.x * n.x * k, s * m, -s * n.x}; b = {m, s + n.y * n.y * k, -n.y}; }

// ---- sampling: Owen-scrambled (0,2) sequence, decorrelated per pixel and per dimension
static inline uint32_t hashu(uint32_t x) { x ^= x >> 16; x *= 0x7feb352dU; x ^= x >> 15; x *= 0x846ca68bU; return x ^ (x >> 16); }
static inline uint32_t rev(uint32_t x) { x = (x << 16) | (x >> 16); x = ((x & 0x00ff00ff) << 8) | ((x & 0xff00ff00) >> 8); x = ((x & 0x0f0f0f0f) << 4) | ((x & 0xf0f0f0f0) >> 4); x = ((x & 0x33333333) << 2) | ((x & 0xcccccccc) >> 2); return ((x & 0x55555555) << 1) | ((x & 0xaaaaaaaa) >> 1); }
static inline uint32_t lk(uint32_t x, uint32_t s) { x += s; x ^= x * 0x6c50b47cU; x ^= x * 0xb82f1e52U; x ^= x * 0xc7afe638U; x ^= x * 0x8d22f6e6U; return x; }
struct Rng { uint32_t seed, i, mask, d; // i is shuffled inside the (power of two) sample count, then both coordinates are Owen-scrambled
  inline void two(float &a, float &b) { uint32_t s = hashu(seed + 0x9e3779b9U * ++d), j = i ^ (s >> 7 & mask), y = 0; for (uint32_t k = j, v = 1u << 31; k; k >>= 1, v ^= v >> 1) if (k & 1) y ^= v; uint32_t x = rev(lk(j, s)); y = rev(lk(rev(y), s ^ 0x5bd1e995U)); a = (x >> 8) * 5.9604645e-8f; b = (y >> 8) * 5.9604645e-8f; } };

struct Prim { int type, tex, id; float hx, hy, hz, w0, w1, rad, lip, split, rough, metal; V c1, c2, em; };
struct alignas(64) Block { float r[9][16], t[3][16], h[3][16]; int n; int id[16]; };
struct alignas(64) Bounds { float lo[3][16], hi[3][16]; };
struct Tex { const uint8_t *p; int w, h; };
struct Cam { V o, f, r, u; float tanh, ortho, focus, lens; };
struct Light { V p; float rad; V c; float ref; };

static inline float sdf(const Prim &p, float x, float y, float z) {
  if (p.type == 3) { Prim q = p; q.type = 0; return std::max(sdf(q, x, y, z), (z - std::max(x, y)) * .7071f); } // cube minus the wedge that would hide the far corner
  float qx, qy, qz;
  if (p.type == 0) { float k = clamp01((x + p.hx) / (2 * p.hx)), w = p.w0 + (p.w1 - p.w0) * k; qx = std::fabs(x) - p.hx + p.rad; qy = std::fabs(y) - w + p.rad; qz = std::fabs(z) - p.hz + p.rad; }
  else { float rho = std::sqrt(x * x + y * y); qx = p.type == 1 ? std::fabs(rho - (p.hx - p.w0)) - p.w0 + p.rad : rho - p.hx + p.rad; qy = -1e3f; qz = std::fabs(z) - p.hz + p.rad; }
  float mx = std::max(qx, std::max(qy, qz)); if (mx <= 0) return (mx - p.rad) * p.lip;
  float a = std::max(qx, 0.f), b = std::max(qy, 0.f), c = std::max(qz, 0.f); return (std::sqrt(a * a + b * b + c * c) - p.rad) * p.lip;
}
static float LUT[256]; static bool lutOk = false;

struct Scene {
  int S, nb; std::vector<Prim> pr; std::vector<Block> bl; std::vector<Bounds> bd; std::vector<Tex> tx; std::vector<Light> li;
  int wallOn, wallTex; float A[6]; V wallOut; float wRough, wSpec, wMetal; V top, bot; float strip; float paper;
  V texel(const Tex &t, float u, float v, V out) const {
    u = u * t.w - .5f; v = v * t.h - .5f; int x = (int)std::floor(u), y = (int)std::floor(v); if (x < 0 || y < 0 || x >= t.w - 1 || y >= t.h - 1) return out;
    float a = u - x, b = v - y; const uint8_t *q = t.p + 3 * (size_t)(y * (size_t)t.w + x), *r = q + 3 * (size_t)t.w; float w00 = (1 - a) * (1 - b), w10 = a * (1 - b), w01 = (1 - a) * b, w11 = a * b;
    return {LUT[q[0]] * w00 + LUT[q[3]] * w10 + LUT[r[0]] * w01 + LUT[r[3]] * w11, LUT[q[1]] * w00 + LUT[q[4]] * w10 + LUT[r[1]] * w01 + LUT[r[4]] * w11, LUT[q[2]] * w00 + LUT[q[5]] * w10 + LUT[r[2]] * w01 + LUT[r[5]] * w11};
  }
  // nearest hit; id -1 none, -2 wall. any = stop at the first occluder
  bool trace(int s, V o, V d, float tmax, bool any, float &T, int &id, V &lp) const {
    float best = tmax; id = -1;
    if (wallOn && d.z < -1e-6f) { float t = -o.z / d.z; if (t > 1e-4f && t < best) { best = t; id = -2; if (any) { T = t; return true; } } }
    const Bounds &B = bd[s];
    __m512 ox = _mm512_set1_ps(o.x), oy = _mm512_set1_ps(o.y), oz = _mm512_set1_ps(o.z), dx = _mm512_set1_ps(d.x), dy = _mm512_set1_ps(d.y), dz = _mm512_set1_ps(d.z), tiny = _mm512_set1_ps(1e-9f);
    auto ax = [&](const float *lo, const float *hi, float oo, float dd, __m512 &n, __m512 &f) { __m512 iv = _mm512_set1_ps(1.f / (std::fabs(dd) < 1e-9f ? 1e-9f : dd)), q = _mm512_set1_ps(oo), a = _mm512_mul_ps(_mm512_sub_ps(_mm512_load_ps(lo), q), iv), b = _mm512_mul_ps(_mm512_sub_ps(_mm512_load_ps(hi), q), iv); n = _mm512_max_ps(n, _mm512_min_ps(a, b)); f = _mm512_min_ps(f, _mm512_max_ps(a, b)); };
    __m512 n = _mm512_setzero_ps(), f = _mm512_set1_ps(best); ax(B.lo[0], B.hi[0], o.x, d.x, n, f); ax(B.lo[1], B.hi[1], o.y, d.y, n, f); ax(B.lo[2], B.hi[2], o.z, d.z, n, f);
    unsigned bm = _mm512_cmp_ps_mask(n, f, _CMP_LE_OQ) & ((1u << nb) - 1);
    while (bm) { int b = __builtin_ctz(bm); bm &= bm - 1; const Block &K = bl[(size_t)s * nb + b];
      auto L = [&](const float *a) { return _mm512_load_ps(a); };
      __m512 lx = _mm512_fmadd_ps(L(K.r[0]), ox, _mm512_fmadd_ps(L(K.r[1]), oy, _mm512_fmadd_ps(L(K.r[2]), oz, L(K.t[0])))), ly = _mm512_fmadd_ps(L(K.r[3]), ox, _mm512_fmadd_ps(L(K.r[4]), oy, _mm512_fmadd_ps(L(K.r[5]), oz, L(K.t[1])))), lz = _mm512_fmadd_ps(L(K.r[6]), ox, _mm512_fmadd_ps(L(K.r[7]), oy, _mm512_fmadd_ps(L(K.r[8]), oz, L(K.t[2]))));
      __m512 ex = _mm512_fmadd_ps(L(K.r[0]), dx, _mm512_fmadd_ps(L(K.r[1]), dy, _mm512_fmadd_ps(L(K.r[2]), dz, tiny))), ey = _mm512_fmadd_ps(L(K.r[3]), dx, _mm512_fmadd_ps(L(K.r[4]), dy, _mm512_fmadd_ps(L(K.r[5]), dz, tiny))), ez = _mm512_fmadd_ps(L(K.r[6]), dx, _mm512_fmadd_ps(L(K.r[7]), dy, _mm512_fmadd_ps(L(K.r[8]), dz, tiny)));
      __m512 one = _mm512_set1_ps(1), ix = _mm512_div_ps(one, ex), iy = _mm512_div_ps(one, ey), iz = _mm512_div_ps(one, ez), nx = _mm512_mul_ps(ix, lx), ny = _mm512_mul_ps(iy, ly), nz = _mm512_mul_ps(iz, lz), kx = _mm512_mul_ps(_mm512_abs_ps(ix), L(K.h[0])), ky = _mm512_mul_ps(_mm512_abs_ps(iy), L(K.h[1])), kz = _mm512_mul_ps(_mm512_abs_ps(iz), L(K.h[2])), zero = _mm512_setzero_ps();
      __m512 tn = _mm512_max_ps(_mm512_max_ps(_mm512_sub_ps(zero, _mm512_add_ps(nx, kx)), _mm512_sub_ps(zero, _mm512_add_ps(ny, ky))), _mm512_sub_ps(zero, _mm512_add_ps(nz, kz))), tf = _mm512_min_ps(_mm512_min_ps(_mm512_sub_ps(kx, nx), _mm512_sub_ps(ky, ny)), _mm512_sub_ps(kz, nz)); tn = _mm512_max_ps(tn, zero);
      unsigned m = _mm512_cmp_ps_mask(tn, tf, _CMP_LE_OQ) & _mm512_cmp_ps_mask(tn, _mm512_set1_ps(best), _CMP_LT_OQ) & ((1u << K.n) - 1); if (!m) continue;
      alignas(64) float a[8][16]; _mm512_store_ps(a[0], lx); _mm512_store_ps(a[1], ly); _mm512_store_ps(a[2], lz); _mm512_store_ps(a[3], ex); _mm512_store_ps(a[4], ey); _mm512_store_ps(a[5], ez); _mm512_store_ps(a[6], tn); _mm512_store_ps(a[7], tf);
      while (m) { int i = __builtin_ctz(m); m &= m - 1; const Prim &p = pr[K.id[i]]; float t = a[6][i], tE = std::min(a[7][i], best + 1e-3f); bool hit = false; float x, y, z;
        for (int q = 0; q < 48 && t <= tE; q++) { x = a[0][i] + a[3][i] * t; y = a[1][i] + a[4][i] * t; z = a[2][i] + a[5][i] * t; float e = sdf(p, x, y, z); if (e < 4e-4f) { hit = true; break; } t += e; }
        if (!hit) continue; if (any) { T = t; id = K.id[i]; return true; }
        if (t < best) { best = t; id = K.id[i]; lp = {x, y, z}; } } }
    T = best; return id != -1;
  }
  V env(V d, bool spec) const { float k = clamp01(d.z * .5f + .5f); V c = bot * (1 - k) + top * k; // studio strips are only seen by the glossy coat
    if (spec && strip > 0) { float a = std::atan2(d.y, d.x), e = d.z; auto box = [](float x, float c, float w) { float q = std::fabs(x - c); q = q > 3.14159f ? 6.28318f - q : q; return clamp01((w - q) * 9.f); }; float s = 1.5f * box(a, 2.2f, .55f) * clamp01((e - .10f) * 5) * clamp01((.75f - e) * 5) + .8f * box(a, -.35f, .30f) * clamp01((e - .05f) * 5) * clamp01((.6f - e) * 5) + 1.0f * clamp01((e - .86f) * 9); c = c + V{1, .985f, .95f} * (s * strip); } return c; }
};
static float PAPER[512 * 512][3]; static bool paperOk = false; // fibre brightness and a tiny normal tilt, tiled every 5.12 units
static void makePaper() {
  auto h = [](int i, int j, int m, int n) { return (hashu((uint32_t)((i % m + m) % m) * 73856093u ^ (uint32_t)((j % n + n) % n) * 19349663u ^ (uint32_t)m * 83492791u) & 0xffff) / 65535.f; };
  auto vn = [&](float x, float y, int m, int n) { int i = (int)std::floor(x), j = (int)std::floor(y); float a = x - i, b = y - j; a = a * a * (3 - 2 * a); b = b * b * (3 - 2 * b); return (h(i, j, m, n) * (1 - a) + h(i + 1, j, m, n) * a) * (1 - b) + (h(i, j + 1, m, n) * (1 - a) + h(i + 1, j + 1, m, n) * a) * b; };
  for (int y = 0; y < 512; y++) for (int x = 0; x < 512; x++) { float u = x / 512.f, v = y / 512.f, *q = PAPER[y * 512 + x]; q[0] = vn(u * 120, v * 120, 120, 120) + .6f * vn(u * 250, v * 190, 250, 190) + .5f * vn(u * 40, v * 256, 40, 256) - 1.05f; q[1] = vn(u * 200, v * 200, 200, 200) - .5f; q[2] = vn(u * 201, v * 199, 201, 199) - .5f; }
  paperOk = true;
}

extern "C" int pt_render(int W, int H, int y0, int y1, int spp, int S, int n, const int *type, const int *tex, const int *group, const float *half, const float *w0, const float *w1, const float *rad, const float *c1, const float *c2, const float *split, const float *rough, const float *metal, const float *emis, const float *pos, const float *rot,
  const float *camf, int nl, const float *lightf, const float *envf, const float *wallf, int nt, const uint8_t **tp, const int *tw, const int *th, uint32_t seed, float *rgb, float *alb, float *nrm) {
  if (!lutOk) { for (int i = 0; i < 256; i++) { float c = i / 255.f; LUT[i] = c <= .04045f ? c / 12.92f : std::pow((c + .055f) / 1.055f, 2.4f); } lutOk = true; } if (!paperOk) makePaper();
  Scene sc; sc.S = S; sc.pr.resize(n);
  for (int i = 0; i < n; i++) { Prim &p = sc.pr[i]; p.type = type[i]; p.tex = tex[i]; p.id = i; p.hx = half[3 * i]; p.hy = half[3 * i + 1]; p.hz = half[3 * i + 2]; p.w0 = w0[i]; p.w1 = w1[i]; p.rad = std::min(rad[i], std::min(std::min(p.hx, p.hz), p.type == 0 || p.type == 3 ? std::min(p.w0, p.w1) : p.type == 1 ? p.w0 : p.hx)); float sl = p.type == 0 ? (p.w1 - p.w0) / (2 * p.hx) : 0; p.lip = 1 / std::sqrt(1 + sl * sl); p.split = split[i]; p.rough = rough[i]; p.metal = metal[i]; p.c1 = {c1[3 * i], c1[3 * i + 1], c1[3 * i + 2]}; p.c2 = {c2[3 * i], c2[3 * i + 1], c2[3 * i + 2]}; p.em = {emis[3 * i], emis[3 * i + 1], emis[3 * i + 2]}; }
  // pack bars into blocks of 16 per group
  std::vector<std::vector<int>> blk; { int ng = 0; for (int i = 0; i < n; i++) ng = std::max(ng, group[i] + 1); for (int g = 0; g < ng; g++) { std::vector<int> cur; for (int i = 0; i < n; i++) if (group[i] == g && half[3 * i] > 1e-3f && half[3 * i + 2] > 1e-3f) { cur.push_back(i); if (cur.size() == 16) { blk.push_back(cur); cur.clear(); } } if (cur.size()) blk.push_back(cur); } }
  int nb = (int)blk.size(); if (nb > 16) return -1; sc.nb = nb; sc.bl.resize((size_t)S * std::max(nb, 1)); sc.bd.resize(S);
  for (int s = 0; s < S; s++) { Bounds &B = sc.bd[s]; for (int k = 0; k < 3; k++) for (int j = 0; j < 16; j++) { B.lo[k][j] = 1e9f; B.hi[k][j] = -1e9f; }
    for (int b = 0; b < nb; b++) { Block &K = sc.bl[(size_t)s * nb + b]; memset(&K, 0, sizeof K); K.n = (int)blk[b].size(); for (int j = 0; j < K.n; j++) { int i = blk[b][j]; const float *R = rot + 9 * ((size_t)s * n + i), *c = pos + 3 * ((size_t)s * n + i); K.id[j] = i; for (int q = 0; q < 9; q++) K.r[q][j] = R[q]; for (int q = 0; q < 3; q++) { K.t[q][j] = -(R[3 * q] * c[0] + R[3 * q + 1] * c[1] + R[3 * q + 2] * c[2]); K.h[q][j] = half[3 * i + q]; }
      for (int q = 0; q < 3; q++) { float e = std::fabs(R[q]) * half[3 * i] + std::fabs(R[3 + q]) * half[3 * i + 1] + std::fabs(R[6 + q]) * half[3 * i + 2] + 1e-3f; B.lo[q][b] = std::min(B.lo[q][b], c[q] - e); B.hi[q][b] = std::max(B.hi[q][b], c[q] + e); } } } }
  std::vector<Cam> cams(S); for (int s = 0; s < S; s++) { const float *q = camf + 16 * s; cams[s] = {{q[0], q[1], q[2]}, {q[3], q[4], q[5]}, {q[6], q[7], q[8]}, {q[9], q[10], q[11]}, q[12], q[13], q[14], q[15]}; }
  for (int i = 0; i < nl; i++) { const float *q = lightf + 8 * i; sc.li.push_back({{q[0], q[1], q[2]}, q[3], {q[4], q[5], q[6]}, q[7]}); }
  sc.top = {envf[0], envf[1], envf[2]}; sc.bot = {envf[3], envf[4], envf[5]}; sc.strip = envf[6];
  sc.wallOn = (int)wallf[0]; sc.wallTex = (int)wallf[1]; for (int i = 0; i < 6; i++) sc.A[i] = wallf[2 + i]; sc.wallOut = {wallf[8], wallf[9], wallf[10]}; sc.wRough = wallf[11]; sc.wSpec = wallf[12]; sc.wMetal = wallf[13]; sc.paper = wallf[14];
  for (int i = 0; i < nt; i++) sc.tx.push_back({tp[i], tw[i], th[i]});
  const float asp = (float)W / H, PI = 3.14159265f;
  uint32_t msk = 1; while ((int)msk < spp) msk <<= 1; msk -= 1; if ((msk + 1) != (uint32_t)spp) msk >>= 1;
  for (int y = y0; y < y1; y++) for (int x = 0; x < W; x++) {
    V sum{0, 0, 0}, sa{0, 0, 0}, sn{0, 0, 0}; uint32_t ps = hashu((uint32_t)(y * W + x) + seed * 0x9E3779B1u);
    for (int i = 0; i < spp; i++) {
      Rng R{ps, (uint32_t)i, msk, 0}; float j1, j2, l1, l2, tm, lb; R.two(j1, j2); R.two(l1, l2); R.two(tm, lb); int s = std::min(S - 1, (int)(tm * S)); const Cam &c = cams[s];
      // tent-filtered pixel sample
      auto tent = [](float u) { return u < .5f ? std::sqrt(2 * u) - 1 : 1 - std::sqrt(2 - 2 * u); };
      float px = ((x + .5f + .75f * tent(j1)) / W * 2 - 1) * asp, py = 1 - (y + .5f + .75f * tent(j2)) / H * 2; V o, d;
      if (c.ortho > 0) { o = c.o + c.r * (px * c.ortho) + c.u * (py * c.ortho); d = c.f; }
      else { d = c.f + c.r * (px * c.tanh) + c.u * (py * c.tanh); o = c.o; if (c.lens > 0) { float a = 2 * PI * l1, q = std::sqrt(l2) * c.lens; V off = c.r * (std::cos(a) * q) + c.u * (std::sin(a) * q); d = d * c.focus - off; o = o + off; } d = norm(d); }
      V thr{1, 1, 1}, L{0, 0, 0}; bool spec = true;
      for (int dep = 0; dep < 3; dep++) {
        float t; int id; V lp; if (!sc.trace(s, o, d, 1e6f, false, t, id, lp)) { V e = sc.env(d, spec && dep > 0); L = L + thr * e; if (!dep) { sa = sa + V{1, 1, 1}; } break; }
        V p = o + d * t, N, a, em{0, 0, 0}; float rg, mt, f0;
        if (id == -2) { N = {0, 0, 1}; a = sc.wallOut; if (sc.wallTex >= 0) a = sc.texel(sc.tx[sc.wallTex], sc.A[0] * p.x + sc.A[1] * p.y + sc.A[2], sc.A[3] * p.x + sc.A[4] * p.y + sc.A[5], sc.wallOut); rg = sc.wRough; mt = sc.wMetal; f0 = sc.wSpec;
          if (sc.paper > 0 && !dep) { const float *g = PAPER[((int)(p.y * 100 + 51200) & 511) * 512 + ((int)(p.x * 100 + 51200) & 511)]; a = a * (1 + sc.paper * .035f * g[0]); N = norm({sc.paper * .05f * g[1], sc.paper * .05f * g[2], 1}); } }
        else { const Prim &q = sc.pr[id]; const float h = 1.5e-3f; V g{sdf(q, lp.x + h, lp.y, lp.z) - sdf(q, lp.x - h, lp.y, lp.z), sdf(q, lp.x, lp.y + h, lp.z) - sdf(q, lp.x, lp.y - h, lp.z), sdf(q, lp.x, lp.y, lp.z + h) - sdf(q, lp.x, lp.y, lp.z - h)}; g = norm(g);
          const float *M = rot + 9 * ((size_t)s * n + id); N = norm({M[0] * g.x + M[3] * g.y + M[6] * g.z, M[1] * g.x + M[4] * g.y + M[7] * g.z, M[2] * g.x + M[5] * g.y + M[8] * g.z});
          a = q.split > -1 && lp.x / q.hx > q.split ? q.c2 : q.c1; if (q.tex >= 0 && g.z > .6f) a = sc.texel(sc.tx[q.tex], lp.x / q.hx * .5f + .5f, .5f - lp.y / q.hy * .5f, a); rg = q.rough; mt = q.metal; f0 = .04f; em = q.em; }
        if (dot(N, d) > 0) N = N * -1.f;
        if (em.x + em.y + em.z > 0) L = L + thr * em;
        if (!dep) { sa = sa + (mt > .5f ? a * .5f + V{.5f, .5f, .5f} : a); sn = sn + N; }
        float nv = std::max(1e-3f, -dot(N, d)); V F0 = V{f0, f0, f0} * (1 - mt) + a * mt; float fr = std::pow(1 - nv, 5.f); V F = F0 + (V{1, 1, 1} - F0) * (fr * (1 - .6f * rg)); float pS = mt > .5f ? 1.f : std::min(.9f, std::max(.08f, 2.f * lum(F))); if (f0 <= 0 && mt < .5f) { pS = 0; F = {0, 0, 0}; } if (dep && mt < .5f && rg > .3f) { pS = 0; F = {0, 0, 0}; }  // coat only on what the camera sees
        o = p + N * 2e-3f; float al = std::max(.02f, rg * rg);
        // direct light: every light at the first hit, one random light afterwards
        int nL = (int)sc.li.size(), k0 = 0, k1 = nL; float wl = 1; if (dep && nL > 1) { float a1, a2; R.two(a1, a2); k0 = std::min(nL - 1, (int)(a1 * nL)); k1 = k0 + 1; wl = (float)nL; }
        for (int k = k0; k < k1; k++) { const Light &l = sc.li[k]; float a1, a2; R.two(a1, a2); V tl = l.p - p, b1, b2; V nl0 = norm(tl); basis(nl0, b1, b2); float r = l.rad * std::sqrt(a1), ph = 2 * PI * a2; tl = tl + b1 * (r * std::cos(ph)) + b2 * (r * std::sin(ph)); float D = std::sqrt(dot(tl, tl)); V ld = tl * (1 / D); float nl = dot(N, ld); if (nl <= 0) continue; float T; int hid; V q; if (sc.trace(s, o, ld, D, true, T, hid, q)) continue;
          V E = l.c * (wl * l.ref * l.ref / (D * D) * nl); L = L + thr * a * E * (1 - mt) * (V{1, 1, 1} - F);
          V hv = norm(ld - d); float nh = std::max(0.f, dot(N, hv)), vh = std::max(0.f, dot(ld, hv)), a2_ = al * al, dn = nh * nh * (a2_ - 1) + 1, Dg = a2_ / (PI * dn * dn), kk = (rg + 1) * (rg + 1) / 8, G = 1 / ((nl * (1 - kk) + kk) * (nv * (1 - kk) + kk)); V Fh = F0 + (V{1, 1, 1} - F0) * std::pow(1 - vh, 5.f); if (f0 > 0 || mt > .5f) { V sp = thr * Fh * E * std::min(40.f, Dg * G * .25f * PI); L = L + sp; } }
        if (dep == 2) { L = L + thr * a * (sc.top * .6f) * (1 - mt * .5f); break; }
        float a1, a2, q1, q2; R.two(q1, q2); R.two(a1, a2); V b1, b2; basis(N, b1, b2);
        if (q1 < pS) { float ph = 2 * PI * a1, ct = std::sqrt((1 - a2) / (1 + (al * al - 1) * a2)), st = std::sqrt(std::max(0.f, 1 - ct * ct)); V hv = b1 * (st * std::cos(ph)) + b2 * (st * std::sin(ph)) + N * ct; d = norm(d - hv * (2 * dot(d, hv))); if (dot(d, N) <= 0) break; thr = thr * F * (1 / pS); spec = true; }
        else { float ph = 2 * PI * a1, r = std::sqrt(a2); d = norm(b1 * (r * std::cos(ph)) + b2 * (r * std::sin(ph)) + N * std::sqrt(std::max(0.f, 1 - a2))); thr = thr * a * (V{1, 1, 1} - F) * ((1 - mt) / (1 - pS)); spec = false; }
        if (lum(thr) < .004f) break;
      }
      float m = std::max(L.x, std::max(L.y, L.z)); if (!(m < 1e4f)) continue; if (m > 24) L = L * (24 / m); sum = sum + L;
    }
    size_t k = 3 * ((size_t)y * W + x); float q = 1.f / spp; rgb[k] = sum.x * q; rgb[k + 1] = sum.y * q; rgb[k + 2] = sum.z * q; alb[k] = sa.x * q; alb[k + 1] = sa.y * q; alb[k + 2] = sa.z * q; nrm[k] = sn.x * q; nrm[k + 1] = sn.y * q; nrm[k + 2] = sn.z * q;
  }
  return 0;
}
