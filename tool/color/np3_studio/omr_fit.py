"""Recipe -> E-M1 II chip values (.OMR) by per-recipe optimisation (EM1II_COLOR_RECIPE_PLAN.md 3.4, 3.5). numpy only, deterministic.

Target F_R(x) = N_R(T(x)):  x = the camera's own Natural colour, T = bridge (Olympus base -> Nikon base), N_R = Nikon model.
Chip  P(x)  = R/G/B curves (65 knots -> 257) -> 12-sector hue / sat / light in YCbCr (caduceus_model, camera-measured).
1. curves: closed form on the neutral axis   2. 36 sector values: damped Gauss-Newton, then integer coordinate descent
3. guards G1..G7; smoothing is raised until they pass.
"""
import json, os, sys
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__))
for _d in ("np3", "np3_caduceus"):
    _p = os.path.join(HERE, "..", _d)
    if _p not in sys.path:
        sys.path.insert(0, _p)
import np3_render as R                                                   # noqa: E402
import caduceus_model as CM                                              # noqa: E402
import nikon_model as NM                                                 # noqa: E402
from colorlib import srgb_to_lab, delta_e2000, delta_e_srgb, linear_to_srgb              # noqa: E402

FITTER_VERSION = 2
HUE_LIM, LIGHT_LIM, SAT_LO, SAT_HI = 15, 15, -10, 10       # the camera clamps raw S to +-10
NB = 720
KN65 = np.linspace(0, 1, 65)
# G2: 12 in the plan; at 12 the curve was bent by up to 0.03 (120 codes) to save 1.5 codes of storage error. 40 = 5 codes of 4095.
X257 = np.minimum(16 * np.arange(257), 4095) / 4095.0
GAP = np.abs((CM.CENTRE - np.roll(CM.CENTRE, -1) + 180) % 360 - 180)      # degrees to the next sector
HUE_STEP_MAX = np.maximum(1, np.floor(0.5 * GAP / abs(CM.HUE_DEG_PER_STEP))).astype(int)      # G3
G1_SLOPE, G1_SHADOW, G2_CURV, G4_SV, G5_DE, G6_GAIN, G7_CLIP = 3.0, 2.0, 40.0, 2.5, 2.0, 1.8, 0.02


def _weights():
    h = (np.arange(NB) + 0.5) * (360 / NB)
    d = (h[:, None] - (CM.CENTRE + CM.ANGLE_OFFSET) % 360 + 540) % 360 - 180
    w = np.maximum(0, np.cos(np.clip(d / CM.WIDTH, -1, 1) * np.pi / 2)); s = w.sum(1, keepdims=True)
    return np.where(s > 1e-6, w / np.maximum(s, 1e-6), 1 / 12)


WB = _weights()


def expand(c65):
    """What the camera does with the stored curve: 65 -> 257 knots, linear, 12 bit."""
    c = np.asarray(c65, int)
    i = np.arange(257); a, f = np.minimum(i >> 2, 63), i - 4 * np.minimum(i >> 2, 63)
    return (c[:, a] * (4 - f) + c[:, a + 1] * f + 2) >> 2


def params(v):
    v = np.asarray(v, float)
    s = v[24:]
    sat = np.where(s >= 0, s * CM.GAIN_POS, s * CM.GAIN_NEG) / 5 * CM.SAT_SCALE / 1000
    return v[:12] * np.radians(CM.HUE_DEG_PER_STEP), np.interp(v[12:24], np.arange(-15, 16), CM.L_LUT) / 4096, sat


class Pre:
    """Everything before the sectors, fixed for a given curve and colour set."""
    def __init__(self, x, c257):
        xs = np.minimum(16 * np.arange(257), 4095) / 4095.0
        z = np.stack([np.interp(x[:, k], xs, c257[k] / 4095.0) for k in range(3)], -1)
        self.y, cb, cr = CM._ycc(z)
        self.h = np.arctan2(cr, cb); self.c = np.hypot(cb, cr); self.k = np.minimum(1, self.c / 0.25)
        self.W = WB[np.minimum(NB - 1, (np.degrees(self.h) % 360 * (NB / 360)).astype(int))]

    def rgb(self, v, clip=True):
        hu, li, sa = params(v)
        a = self.h + self.W @ hu; c = self.c * np.clip(1 + self.W @ sa, 0, 3); y = self.y + (self.W @ li) * self.k
        cb, cr = c * np.cos(a), c * np.sin(a)
        o = np.stack([y + 1.402 * cr, y - 0.344136 * cb - 0.714136 * cr, y + 1.772 * cb], -1)
        return np.clip(o, 0, 1) if clip else o


def chip(x, c65, v):
    return Pre(np.asarray(x, float).reshape(-1, 3), expand(c65)).rgb(v).reshape(np.shape(x))


# ------------------------------------------------------------------------------------------------ targets
def nikon(n, sigma=None, variant=0, p=None):
    """rgb -> Nikon-model rgb.  sigma / variant / p: the alternatives used for the uncertainty U."""
    z = {1: lambda b, c: (50, 0), 2: lambda b, c: (100 - b, -c)}.get(variant)
    return lambda x: NM.render(n, x, p, sigma, z)


BRIDGE_FILE = os.path.join(HERE, "calib", "bridge.json")


def load_bridge(path=BRIDGE_FILE):
    """Olympus Natural -> Nikon base (measured L curve, chroma gain); None when there is no file."""
    if not path or not os.path.exists(path):
        return None
    d = json.load(open(path, encoding="utf-8")); s = PchipLite(d["knots"], d["L"])

    def f(x):
        l = srgb_to_lab(x); return lab_to_srgb(np.stack([s(l[..., 0]), l[..., 1] * d["chroma"], l[..., 2] * d["chroma"]], -1))
    f.id = d["id"]
    return f


class PchipLite:
    """monotone cubic through the bridge knots (Fritsch-Carlson)."""
    def __init__(self, x, y):
        x, y = np.asarray(x, float), np.asarray(y, float); h, d = np.diff(x), np.diff(y) / np.diff(x); m = np.r_[d[0], np.zeros(len(x) - 2), d[-1]]
        for i in range(1, len(x) - 1):
            if d[i - 1] * d[i] > 0:
                a, b = 2 * h[i] + h[i - 1], h[i] + 2 * h[i - 1]; m[i] = (a + b) / (a / d[i - 1] + b / d[i])
        self.x, self.y, self.m, self.h = x, y, m, h

    def __call__(self, v):
        v = np.clip(v, self.x[0], self.x[-1]); i = np.clip(np.searchsorted(self.x, v, "right") - 1, 0, len(self.h) - 1); t = (v - self.x[i]) / self.h[i]
        return (2 * t ** 3 - 3 * t ** 2 + 1) * self.y[i] + (t ** 3 - 2 * t ** 2 + t) * self.h[i] * self.m[i] + (3 * t ** 2 - 2 * t ** 3) * self.y[i + 1] + (t ** 3 - t ** 2) * self.h[i] * self.m[i + 1]


def lab_to_srgb(lab):
    fy = (lab[..., 0] + 16) / 116; f = np.stack([fy + lab[..., 1] / 500, fy, fy - lab[..., 2] / 200], -1)
    xyz = np.where(f > 6 / 29, f ** 3, 3 * (6 / 29) ** 2 * (f - 4 / 29)) * _WHITE
    return np.clip(linear_to_srgb(np.clip(xyz @ _XYZ2RGB, 0, 1)), 0, 1)


_c = np.eye(3); _l = srgb_to_lab(_c); _fy = (_l[:, 0] + 16) / 116; _f = np.stack([_fy + _l[:, 1] / 500, _fy, _fy - _l[:, 2] / 200], -1)
_WHITE = 1.0                                                              # white-relative XYZ throughout (the Lab white cancels)
_XYZ2RGB = np.linalg.inv(np.where(_f > 6 / 29, _f ** 3, 3 * (6 / 29) ** 2 * (_f - 4 / 29)))


def target(n, bridge=None, **k):
    N = nikon(n, **k); return N if bridge is None else (lambda x: N(bridge(x)))


def uncertainty(n, x, bridge=None):
    """largest mean dE between the model and its plausible alternatives (blender width, zone meaning, tone per channel)."""
    t = x if bridge is None else bridge(x); b = nikon(n)(t)
    alts = (dict(sigma=20), dict(sigma=32), dict(variant=1), dict(variant=2), dict(p=dict(NM.PAR, alpha=1.0)), dict(p=dict(NM.PAR, g_bright=0.12)))
    return float(max(delta_e_srgb(b, nikon(n, **k)(t)).mean() for k in alts))


# ------------------------------------------------------------------------------------------------ colour set
def colour_set(pixels, n_syn=4096, seed=7):
    """(x, w): low-discrepancy colours inside the gamut + real Natural pixels, with the plan's weights."""
    i = np.arange(1, n_syn + 1)[:, None] + seed
    g = 1.2207440846057596                                               # R3 sequence (golden-ratio generalisation)
    u = (i * np.array([1 / g, 1 / g ** 2, 1 / g ** 3])) % 1
    hue, s, l = u[:, 0] * 360, u[:, 1] ** 0.8, 0.04 + 0.92 * u[:, 2]
    syn = R.hsl_to_rgb(hue, s * 0.85, l)
    x = np.concatenate([syn, pixels]); w = np.concatenate([np.full(len(syn), 0.5 * len(pixels) / len(syn) * 0.5), np.ones(len(pixels))])
    lab = srgb_to_lab(x); c, h = np.hypot(lab[:, 1], lab[:, 2]), np.degrees(np.arctan2(lab[:, 2], lab[:, 1])) % 360
    skin = (c > 10) & (c < 45) & (h > 25) & (h < 75) & (lab[:, 0] > 35); sky = (c > 8) & (h > 220) & (h < 290) & (lab[:, 0] > 35)
    veg = (c > 10) & (h > 95) & (h < 165)
    w = w * np.where(c < 4, 4.0, np.where(skin | sky | veg, 3.0, 1.0))
    return x, w / w.mean()


# ------------------------------------------------------------------------------------------------ fit
def fit_curves(F):
    """R/G/B curves from the target on the neutral axis, made monotone and slope/curvature limited (G1, G2)."""
    t = F(np.repeat(KN65[:, None], 3, 1)); notes = []
    out = []
    for k in range(3):
        y = np.asarray(t[:, k], float); y0 = y.copy()
        if np.any(np.diff(y) < -1e-6):                                   # pool adjacent violators
            b = []
            for v in y:
                b.append([v, 1])
                while len(b) > 1 and b[-2][0] > b[-1][0]:
                    v2, n2 = b.pop(); v1, n1 = b.pop(); b.append([(v1 * n1 + v2 * n2) / (n1 + n2), n1 + n2])
            y = np.concatenate([np.full(m, v) for v, m in b])
        lim = np.where(KN65[:-1] < 0.08, G1_SHADOW, G1_SLOPE) / 64
        for _ in range(400):
            d2 = np.diff(y, 2) * 4096
            bad = np.abs(d2) > G2_CURV
            if not bad.any():
                break
            z = y.copy(); j = np.where(bad)[0] + 1
            z[j] = 0.5 * y[j] + 0.25 * (y[j - 1] + y[j + 1]); y = z
        d = np.diff(y)
        if np.any(d > lim + 1e-9):
            m = np.interp(0.5, KN65, y); d = np.minimum(d, lim); y = np.concatenate([[0], np.cumsum(d)]); y = np.clip(y + m - np.interp(0.5, KN65, y), 0, 1)
        if np.abs(y - y0).max() > 0.004:
            notes.append("%s커브 완화 %.3f" % ("RGB"[k], np.abs(y - y0).max()))
        out.append(np.maximum.accumulate(np.rint(np.clip(y, 0, 1) * 4095).astype(int)))
    return np.array(out), notes


def _lab_w(t):
    c = np.hypot(t[:, 1], t[:, 2]); s = 1 / (1 + 0.045 * c)
    return np.stack([np.ones(len(t)), s, s], -1)


def _smooth_rows(mu):
    """rows penalising neighbour differences beyond what the spacing explains (hue, light, sat)."""
    r = []
    for b, g in ((0, 1.0), (12, 0.6), (24, 0.6)):
        for i in range(12):
            a = np.zeros(36); s = np.sqrt(mu * 30 / GAP[i]) * g; a[b + i], a[b + (i + 1) % 12] = s, -s; r.append(a)
    return np.array(r)


def _fix_hue(v):
    v = v.copy()
    for _ in range(60):
        ok = True
        for i in range(12):
            j = (i + 1) % 12; d = v[i] - v[j]
            if abs(d) > HUE_STEP_MAX[i]:
                ok = False; e = int(abs(d) - HUE_STEP_MAX[i]); s = np.sign(d); v[i] -= s * ((e + 1) // 2); v[j] += s * (e // 2)
        if ok:
            break
    return v


def solve(pre, T, w, mu, slope, v0=None):
    """weighted least squares in (chroma-weighted) Lab; returns integer v[36]."""
    sw = np.sqrt(w / w.sum())[:, None] * _lab_w(T); S = _smooth_rows(mu * 0.01); lo = np.r_[[-HUE_LIM] * 12, [-LIGHT_LIM] * 12, [SAT_LO] * 12]; hi = np.r_[[HUE_LIM] * 12, [LIGHT_LIM] * 12, [SAT_HI] * 12]
    g6w = np.sqrt(w / w.sum()) * 20 * pre.k

    def res(v):
        e = (srgb_to_lab(pre.rgb(v)) - T) * sw
        noise = g6w * np.maximum(0, slope * np.clip(1 + pre.W @ params(v)[2], 0, 3) - np.maximum(G6_GAIN, slope))
        return np.concatenate([e.ravel(), noise, S @ v, 0.004 * v])
    v = np.zeros(36) if v0 is None else np.array(v0, float); r = res(v); f = r @ r; lam = 1e-3
    for _ in range(14):
        J = np.stack([(res(v + d) - r) / 0.5 for d in np.eye(36) * 0.5], 1); H = J.T @ J; g = J.T @ r; done = True
        for _ in range(6):
            nv = np.clip(v - np.linalg.solve(H + lam * np.diag(np.diag(H) + 1e-9), g), lo, hi); nr = res(nv); nf = nr @ nr
            if nf < f:
                done = f - nf < 1e-5 * f; v, r, f, lam = nv, nr, nf, lam / 4; break
            lam *= 8
        if done:
            break
    v = np.rint(v); v[:12] = _fix_hue(v[:12]); r = res(v); f = r @ r
    for _ in range(6):                                                   # integer coordinate descent inside the limits
        moved = False
        for i in range(36):
            for d in (1, -1):
                nv = v.copy(); nv[i] += d
                if nv[i] < lo[i] or nv[i] > hi[i]:
                    continue
                if i < 12 and (abs(nv[i] - nv[(i + 1) % 12]) > HUE_STEP_MAX[i] or abs(nv[i] - nv[i - 1]) > HUE_STEP_MAX[i - 1]):
                    continue
                nr = res(nv); nf = nr @ nr
                if nf < f - 1e-9:
                    v, f, moved = nv, nf, True; break
        if not moved:
            break
    return v.astype(int)


def slope_of(c257, x):
    """mean local slope of the three curves at each colour."""
    d = np.diff(c257, axis=1) / 16.0
    return np.mean([np.interp(x[:, k] * 255.9, np.arange(256) + 0.5, np.convolve(np.pad(d[k], 2, "edge"), np.ones(5) / 5, "valid")) for k in range(3)], 0)


_G = None


def _grid(n=17):
    global _G
    if _G is None:
        g = np.linspace(0.03, 0.97, n); _G = np.stack(np.meshgrid(g, g, g, indexing="ij"), -1).reshape(-1, 3)
    return _G


def jac_lab(f, x, e=0.01):
    """singular values and determinant sign of d Lab(out) / d Lab(in)."""
    def d(q):
        return np.stack([(srgb_to_lab(q(x + e * v)) - srgb_to_lab(q(x - e * v))) / (2 * e) for v in np.eye(3)], -1)
    J = d(f) @ np.linalg.inv(d(lambda t: t)); return np.linalg.svd(J, compute_uv=False)[:, 0], np.linalg.det(J)


def guards(c65, v, x, F=None):
    """dict name -> (value, limit, ok).  x = real pixels."""
    c = expand(c65); g = {}
    d = np.diff(np.asarray(c65) / 4095.0, axis=1) * 64
    g["G1 커브 기울기"] = (float(d.max()), G1_SLOPE, bool(d.min() >= 0 and d.max() <= G1_SLOPE + 0.03 and d[:, KN65[:-1] < 0.08].max() <= G1_SHADOW + 0.03))
    q = np.abs(np.diff(np.asarray(c65) / 4095.0, 2, axis=1) * 4096).max(); g["G2 커브 곡률"] = (float(q), G2_CURV, bool(q <= G2_CURV + 2.1))     # +-0.5 LSB rounding = 2
    h = v[:12]; m = max(abs(h[i] - h[(i + 1) % 12]) / HUE_STEP_MAX[i] for i in range(12)); g["G3 색조 차"] = (float(m), 1.0, bool(m <= 1))
    f = lambda t: chip(t, c65, v); t = _grid(); inside = np.all((f(t) > 0.01) & (f(t) < 0.99), -1); hsv_c = t.max(-1) - t.min(-1); u = t[inside & (hsv_c > 0.05)]
    sv, det = jac_lab(f, u) if len(u) else (np.array([1.0]), np.array([1.0]))
    sv_t, det_t = (np.percentile(jac_lab(F, u)[0], 99.5), float((jac_lab(F, u)[1] <= 0).mean())) if F is not None and len(u) else (0, 0)
    p = float(np.percentile(sv, 99.5)); lim = max(G4_SV, sv_t)                                            # never stricter than the target itself
    g["G4 접힘/신장"] = (p, float(lim), bool((det <= 0).mean() <= max(0.002, det_t) and p <= lim * 1.02))
    a = np.radians(np.arange(0, 360, 15)); dev = dev_t = 0
    for y in (0.2, 0.4, 0.6, 0.8):
        ring = np.clip(np.stack([y + 1.402 * 0.015 * np.sin(a), y - 0.344 * 0.015 * np.cos(a) - 0.714 * 0.015 * np.sin(a), y + 1.772 * 0.015 * np.cos(a)], -1), 0, 1)
        z = np.full((1, 3), y); i = np.linalg.norm(srgb_to_lab(ring) - srgb_to_lab(z), axis=1)
        dv = lambda q: float(np.abs(np.linalg.norm(srgb_to_lab(q(ring)) - srgb_to_lab(q(z)), axis=1) - i).max())
        dev = max(dev, dv(f)); dev_t = max(dev_t, dv(F) if F is not None else 0)
    g["G5 중립 부근"] = (dev, max(G5_DE, dev_t * 1.15), bool(dev <= max(G5_DE, dev_t * 1.15)))
    pr = Pre(x, c); sl = slope_of(c, x); gain = sl * np.clip(1 + pr.W @ params(v)[2], 0, 3); gp = float(np.percentile(gain[pr.c > 0.02], 95)) if (pr.c > 0.02).any() else 1.0
    tl = float(np.percentile(sl, 95)); g["G6 색 잡음"] = (gp, max(G6_GAIN, tl), bool(gp <= max(G6_GAIN, tl) * 1.05))
    clip = lambda o: float(np.mean(np.any((o <= 0.002) | (o >= 0.998), -1))); base = clip(F(x)) if F is not None else clip(x); e = clip(f(x)) - max(base, clip(x))
    g["G7 클립 증가"] = (e, G7_CLIP, bool(e <= G7_CLIP))
    return g


def fit(F, pixels, holdout=None, mus=(1, 4, 16, 64)):
    """F: rgb -> target rgb.  Returns dict(curves 3x65, hue/light/sat int lists, guards, stats, notes)."""
    c65, notes = fit_curves(F); x, w = colour_set(pixels); c = expand(c65); pre = Pre(x, c); T = srgb_to_lab(F(x)); sl = slope_of(c, x); v = None
    mono = float(np.percentile(np.hypot(T[:, 1] - np.median(T[:, 1]), T[:, 2] - np.median(T[:, 2])), 99)) < 12 and float(np.hypot(*(srgb_to_lab(F(np.eye(3) * .8)) - srgb_to_lab(F(np.full((3, 3), .5))))[:, 1:].T).max()) < 8
    over = lambda g: sum(max(0, a / b - 1) + 0.05 for a, b, o in g.values() if not o)
    best = None
    for m in mus:                                                        # smoothing only helps the sector guards; keep it only when it does
        nv = solve(pre, T, w, m, sl, v)
        ng = guards(c65, nv, pixels[:6000], F)
        if mono:                                                         # black and white: the colour axes collapse on purpose
            ng.pop("G4 접힘/신장"); ng.pop("G5 중립 부근")
        k = over(ng)
        if best is None or k < best - 0.03:
            best, mu, v, g = k, m, nv, ng
        else:
            break
        if k == 0:
            break
    if mu > mus[0]:
        notes.append("평활 x%d" % mu)
    q = pixels if holdout is None else holdout; de = delta_e2000(srgb_to_lab(chip(q, c65, v)), srgb_to_lab(F(q)))
    bad = [k for k, (_, _, o) in g.items() if not o]; st = (float(de.mean()), float(np.percentile(de, 95)))
    grade = "C" if st[0] > 2.5 or st[1] > 6 or bad else ("A" if st[0] <= 1.5 and st[1] <= 4 and not notes else "B")
    return dict(curves=c65, hue=v[:12].tolist(), light=v[12:24].tolist(), sat=v[24:].tolist(), guards=g, failed=bad, mean=st[0], p95=st[1], notes=notes, grade=grade, v=v)


# ------------------------------------------------------------------------------------------------ black and white (SHARED.md, OMR +478)
# The camera mixes linear R/G/B into one grey (weights / 1024) and then applies the R/G/B curves; a tint lives in the curves.
MONO_BASE, MONO_GAMMA, MONO_LO, MONO_HI = np.array([306, 601, 117]), 2.2, -1024, 3072
_Y = np.array([0.299, 0.587, 0.114])


def _light(y):
    return srgb_to_lab(np.repeat(np.clip(y, 0, 1)[..., None], 3, -1))[..., 0]


def _toned(y, c65):
    c = expand(c65) / 4095.0; return np.stack([np.interp(y, X257, c[k]) for k in range(3)], -1)


def mono_mix(x, mix):
    return np.clip((np.clip(x, 0, 1) ** MONO_GAMMA) @ (np.asarray(mix, float) / 1024), 0, 1) ** (1 / MONO_GAMMA)


def chip_mono(x, c65, m):
    """rgb -> what the camera makes of a black-and-white recipe (m: dict with mix, rgbtint, cb, cr)."""
    o = _toned(mono_mix(np.asarray(x, float), m["mix"]), c65)
    if not m["rgbtint"]:
        cb, cr = (m["cb"] - 128) / 255, (m["cr"] - 128) / 255; o = o + np.array([1.402 * cr, -0.344136 * cb - 0.714136 * cr, 1.772 * cb])
    return np.clip(o, 0, 1)


def camera(x, r):
    """rgb -> camera prediction for a recipe dict, colour or black and white."""
    return chip_mono(x, r["curves"], r["mono"]) if r.get("mono") else chip(x, r["curves"], r["v"])


def mono_target(F, F0):
    """(rgb -> wanted black-and-white rgb, curves, notes, tinted).  F: the recipe, F0: the same recipe without its per-colour brightness.
    A recipe without per-colour brightness is the camera's own Monotone grey plus tone: how Nikon weighs colours at saturation -100 was never measured."""
    c, notes = fit_curves(F); tinted = float(np.hypot(*srgb_to_lab(np.clip(F(np.repeat(KN65[:, None], 3, 1)), 0, 1))[:, 1:].T).max()) > 1
    if not tinted:
        c = np.repeat(np.rint(c.mean(0))[None].astype(int), 3, 0)
    g = np.linspace(0, 1, 2049); t = _toned(g, c); L = np.maximum.accumulate(_light(t @ _Y)) + np.arange(2049) * 1e-9

    def f(x):
        x = np.asarray(x, float); l = np.interp(mono_mix(x, MONO_BASE), g, L) + _light(F(x) @ _Y) - _light(F0(x) @ _Y)
        return _toned(np.interp(l, L, g), c)
    return f, c, notes, tinted


def fit_mono(r, F, F0, pixels, holdout, gray, split):
    """r: colour fit of the same recipe (its 12 sectors stay in the file for older firmware) -> black-and-white recipe."""
    want, c, notes, tinted = mono_target(F, F0); real = pixels[:: max(1, len(pixels) // 1500)]
    vivid = np.array([v * (1 - s * np.clip(2 - np.abs((h / 60 + np.array([5, 3, 1])) % 6 - 2), 0, 1)) for h in range(0, 360, 20) for s in (.35, .7) for v in (.35, .65, .9)])
    x = np.concatenate([real, vivid]); w = np.r_[np.full(len(real), 1 / len(real)), np.full(len(vivid), .5 / len(vivid))]; t = _light(want(x) @ _Y); lin = x ** MONO_GAMMA
    cost = lambda a: float((w * np.sqrt((_light(_toned(np.clip(lin @ np.r_[a, 1 - a.sum()], 0, 1) ** (1 / MONO_GAMMA), c) @ _Y) - t) ** 2 + .01)).sum())
    a0 = MONO_BASE[:2] / 1024; best, step = (cost(a0) - 1e-3, a0), .4                          # stay on the stock weights unless a mix is better
    while any(gray) and step > .002:
        for i in range(-3, 4):
            for j in range(-3, 4):
                a = a0 + np.array([i, j]) * step / 3; k = np.r_[a, 1 - a.sum()] * 1024
                if k.min() < MONO_LO + 2 or k.max() > MONO_HI - 2:
                    continue
                v = cost(a)
                if v < best[0] - 1e-9:
                    best = (v, a)
        a0 = best[1]; step *= .55
    mix = np.rint(np.r_[best[1], 1 - best[1].sum()] * 1024).astype(int); mix[1] += 1024 - mix.sum()
    m = dict(kind=2 if tinted else 1 if any(gray) else 0, mix=mix.tolist(), rgbtint=tinted, gray=[int(round(max(-100, min(100, k)))) for k in gray], cb=128, cr=128, split=[int(round(k)) for k in split] if tinted else [0] * 5)
    f = lambda q: chip_mono(q, c, m); de = delta_e2000(srgb_to_lab(f(holdout)), srgb_to_lab(want(holdout))); dv = delta_e2000(srgb_to_lab(f(vivid)), srgb_to_lab(want(vivid)))
    g = {k: v for k, v in guards(c, np.zeros(36, int), pixels[:6000]).items() if k[:2] in ("G1", "G2")}; bad = [k for k, (_, _, o) in g.items() if not o]; s = (float(de.mean()), float(np.percentile(de, 95)))
    m.update(vivid=round(float(dv.mean()), 2)); return dict(r, curves=c, mono=m, guards=g, failed=bad, mean=s[0], p95=s[1], notes=notes, grade="C" if s[0] > 2.5 or s[1] > 6 or bad else ("A" if s[0] <= 1.5 and s[1] <= 4 and not notes else "B"))
