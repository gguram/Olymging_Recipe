"""Global colour part of a Lightroom preset on a display-referred sRGB image (numpy).

Adobe does not publish its formulas.  Stage order and the first shapes came from HenriVSL/Photo-Editor (MIT, Copyright (c) 2026 Henri
Lavikainen; AdobeKernels.ci.metal, ColorScience.swift, ToneCurveEvaluator.swift).  The rest was measured on charts exported from
Lightroom 10.1 (calib/lr_kit.py): colour is worked in ProPhoto primaries, a band hue slider at 100 moves a band to its neighbour's centre,
calibration turns / stretches the ProPhoto primaries around grey, and every tone slider has its own measured curve.
calib/lr_fit.json holds the strengths (par) and those curves (tone); it is part of the program."""
import json, os
import numpy as np
from colorlib import linear_to_srgb, srgb_to_linear, LUMA
_f = os.path.join(os.path.dirname(os.path.abspath(__file__)), "calib", "lr_fit.json")
CALIBRATED = os.path.exists(_f); _d = json.load(open(_f, encoding="utf-8")) if CALIBRATED else {}
DEF = dict(hue=1.0, lum_p=.88, lum_m=1.0, lum_pow=.7, bsat_p=1.0, bsat_m=1.0, sat=.95, vib_p=1.09, vib_pp=.68, vib_m=.8, vib_mp=.3, vib_m0=.3, vib_y=1.2, grade=.36, grade_m=.2, glum=.12, glum_g=.09, gfade=.1, glfade=.1,
           gs=.43, ge=.02, gb=.2, gbal=.38, cal_hue=34.0, cal_satp=1.48, cal_satm=1.0, wb_p=1.8, wb_m=1.8, tint=1.0, pair=.35)
PAR = dict(DEF, **_d.get("par", {}))
# slider -> how its measured curves are applied; the curves themselves (at two or three amounts) are in lr_fit.json "tone"
TONE = dict(contrast_p="hue", contrast_m="hue", hl_p="add", hl_m="add", sh_p="mul", sh_m="mul", wh_p="hue", wh_m="add", bk_p="mul", bk_m="ch", psh="hue", pdk="hue", plt="hue", phl="hue")
KN = np.linspace(0, 1, 24); CUR = {k: {int(a): np.array(f) for a, f in v.items()} for k, v in _d.get("tone", {}).items()}
EV_MAX = 0.5                                                             # the rest is shown as exposure compensation
_C = np.array([0, 31.5, 60, 99, 165, 231, 274, 326.5, 360.0])                # band centres, hue in linear ProPhoto (measured)
_XYZ = np.array([[.4124564, .3575761, .1804375], [.2126729, .7151522, .0721750], [.0193339, .1191920, .9503041]])
_BR = np.array([[.8951, .2664, -.1614], [-.7502, 1.7135, .0367], [.0389, -.0685, 1.0296]])
_PP = np.array([[.7976749, .1351917, .0313534], [.2880402, .7118741, .0000857], [0, 0, .8252100]])     # ProPhoto (D50) -> XYZ
_D50, _D65 = np.array([.96422, 1, .82521]), np.array([.95047, 1, 1.08883])


def _hue_rgb(h):
    return np.clip(np.abs((np.asarray(h, float)[..., None] / 60 + np.array([0, 4, 2])) % 6 - 3) - 1, 0, 1)


def _hsv(x):
    mx, mn = x.max(-1), x.min(-1); d = mx - mn; q = np.where(d > 1e-9, d, 1); r, g, b = x[..., 0], x[..., 1], x[..., 2]
    h = np.where(mx == r, (g - b) / q % 6, np.where(mx == g, (b - r) / q + 2, (r - g) / q + 4)) * 60
    return np.where(d > 1e-9, h, 0), np.where(mx > 1e-9, d / np.maximum(mx, 1e-9), 0), mx


def _rgb(h, s, v):
    return v[..., None] * (1 - s[..., None] * (1 - _hue_rgb(h % 360)))


def _bands(h):
    """weights of the eight bands, linear between neighbours"""
    k = np.arange(9.0); t = np.interp(h % 360, _C, k); w = np.maximum(0, 1 - np.abs(t[..., None] - k)); w[..., 0] += w[..., 8]; return w[..., :8]


def spline(pts):
    """smooth cubic through Adobe's points (0..255), second derivative continuous like the DNG SDK's; flat outside the first / last point"""
    x, y = np.array(pts, float).T / 255; h = np.diff(x); d = np.diff(y) / h; n = len(x); A = np.zeros((n, n)); r = np.zeros(n)
    A[0, :2] = 2, 1; r[0] = 3 * d[0]; A[-1, -2:] = 1, 2; r[-1] = 3 * d[-1]
    for i in range(1, n - 1):
        A[i, i - 1:i + 2] = h[i], 2 * (h[i - 1] + h[i]), h[i - 1]; r[i] = 3 * (h[i] * d[i - 1] + h[i - 1] * d[i])
    m = np.linalg.solve(A, r)

    def f(v):
        v = np.clip(v, x[0], x[-1]); i = np.clip(np.searchsorted(x, v, "right") - 1, 0, len(d) - 1); h = x[i + 1] - x[i]; t = (v - x[i]) / h
        return np.clip((2 * t ** 3 - 3 * t ** 2 + 1) * y[i] + (t ** 3 - 2 * t ** 2 + t) * h * m[i] + (3 * t ** 2 - 2 * t ** 3) * y[i + 1] + (t ** 3 - t ** 2) * h * m[i + 1], 0, 1)
    return f


_T = np.linalg.inv(_PP) @ (np.linalg.inv(_BR) @ np.diag(_BR @ _D50 / (_BR @ _D65)) @ _BR) @ _XYZ; _TI = np.linalg.inv(_T); _PL = _PP[1]


def to_pro(x):
    return np.clip(linear_to_srgb(np.clip(srgb_to_linear(x) @ _T.T, 0, 1)), 0, 1)


def from_pro(p):
    return np.clip(linear_to_srgb(np.clip(srgb_to_linear(np.clip(p, 0, 1)) @ _TI.T, 0, 1)), 0, 1)


def by_hue(X, F):
    """curve on the largest and smallest channel, the middle one keeps its place (Adobe's DNG tone curve): the hue stays"""
    a, b = X.max(-1, keepdims=True), X.min(-1, keepdims=True); fa, fb = F(a), F(b); return fb + (X - b) / np.maximum(a - b, 1e-6) * (fa - fb)


def curve(t, amt):
    """output at KN for one slider at amt (1..100) from the measured amounts; past the last one the darker part scales towards 0, the lighter towards 1"""
    a = sorted(t); k = [0] + a
    if amt <= a[-1]:
        i = int(np.searchsorted(k, amt)); f0 = KN if i == 1 else t[k[i - 1]]; g = f0 + (t[k[i]] - f0) * (amt - k[i - 1]) / (k[i] - k[i - 1])
    else:
        f = t[a[-1]]; e = amt / a[-1]; g = np.where(f < KN, KN * (np.maximum(f, 1e-4) / np.maximum(KN, 1e-4)) ** e, 1 - (1 - KN) * (np.maximum(1 - f, 1e-4) / np.maximum(1 - KN, 1e-4)) ** e)
    return np.maximum.accumulate(np.clip(g, 0, 1))


def tone(X, g, mode):
    F = lambda v: np.interp(v, KN, g)
    if mode == "ch":
        return F(X)
    if mode == "hue":
        return by_hue(X, F)
    if mode == "add":
        v = X @ _PL; return np.clip(X + (F(v) - v)[..., None], 0, 1)
    l = srgb_to_linear(X); v = l @ _PL; return np.clip(linear_to_srgb(np.clip(l * (srgb_to_linear(F(linear_to_srgb(v))) / np.maximum(v, 1e-5))[..., None], 0, 1)), 0, 1)


def _white(k, tint):
    def xy(t):
        x = np.polyval([-.2661239e9, -.2343589e6, .8776956e3, .179910] if t <= 4000 else [-3.0258469e9, 2.1070379e6, .2226347e3, .240390], 1 / t)
        return x, np.polyval([-1.1063814, -1.34811020, 2.18555832, -.20219683] if t < 2222 else [-.9549476, -1.37418593, 2.09137015, -.16748867] if t < 4000 else [3.0817580, -5.87338670, 3.75112997, -.37001483], x)

    def uv(t):
        x, y = xy(t); d = -2 * x + 12 * y + 3; return np.array([4 * x / d, 6 * y / d])
    t = uv(k * 1.001) - uv(k * .999); t /= np.hypot(*t); u, v = uv(k) + np.array([t[1], -t[0]]) * tint / 150 * .05
    d = 2 * u - 8 * v + 4; x, y = 3 * u / d, 2 * v / d; return np.array([x / y, 1, (1 - x - y) / y])


def _adapt(a, b):
    return np.linalg.inv(_BR) @ np.diag(_BR @ b / (_BR @ a)) @ _BR


def wb_matrix(p, q):
    a = p["wb"][0] / 100; m = np.linalg.inv(_XYZ) @ _adapt(_white(5500 * np.exp(a * (q["wb_p"] if a > 0 else q["wb_m"])), p["wb"][1] * q["tint"]), _white(5500, 0)) @ _XYZ; return m / (LUMA @ m.sum(1))    # brightness kept


def cal_matrix(p, q):
    """calibration, linear sRGB: each ProPhoto primary turned / stretched around grey, white kept"""
    c = []
    for i in range(3):
        t = np.radians(p["cal"][1 + 2 * i] / 100 * q["cal_hue"]); r = np.array([np.cos(t), np.cos(t - 2 * np.pi / 3), np.cos(t + 2 * np.pi / 3)]) * 2 / 3; a = p["cal"][2 + 2 * i] / 100     # self, next, previous primary
        c.append(1 / 3 + np.roll(r, i) * max(0, 1 + a * (q["cal_satp"] if a > 0 else q["cal_satm"])))
    m = np.array(c).T; return _TI @ (m / m.sum(1, keepdims=True)) @ _T


def _look(x, look):
    """DNG look table: hue / saturation / value in linear ProPhoto HSV, trilinear"""
    a, enc, amt = look; T = np.linalg.inv(_PP) @ _adapt(_D65, _D50) @ _XYZ; h, s, v = _hsv(np.maximum(x @ T.T, 0)); nv, nh, ns, _ = a.shape
    fh = h / 360 * nh; fs = np.clip(s, 0, 1) * (ns - 1); fv = np.clip(linear_to_srgb(np.clip(v, 0, 1)) if enc else v, 0, 1) * (nv - 1)
    i, j, k = np.floor(fh).astype(int), np.minimum(fs.astype(int), ns - 2), np.minimum(fv.astype(int), max(0, nv - 2)); o = 0
    for di in (0, 1):
        for dj in (0, 1):
            for dk in (0, 1) if nv > 1 else (0,):
                w = np.abs(1 - di - (fh - i)) * np.abs(1 - dj - (fs - j)) * (np.abs(1 - dk - (fv - k)) if nv > 1 else 1); o = o + w[..., None] * a[k + dk, (i + di) % nh, j + dj]
    return np.maximum(_rgb(h + amt * o[..., 0], np.clip(s * (1 + amt * (o[..., 1] - 1)), 0, 1), np.maximum(v * (1 + amt * (o[..., 2] - 1)), 0)) @ np.linalg.inv(T).T, 0)


def render(p, rgb, par=None, cur=None):
    q = par or PAR; C = CUR if cur is None else cur; x = np.clip(np.asarray(rgb, float), 0, 1); cal = any(p["cal"][1:]); ev = max(-EV_MAX, min(EV_MAX, p["ev"]))
    if ev or p["look"] is not None or cal or any(p["wb"]):
        l = srgb_to_linear(x)
        if any(p["wb"]):                                                 # fades out towards white, which stays white
            l = l + (l @ wb_matrix(p, q).T - l) * (1 - (x @ LUMA) ** 3)[..., None]
        if cal:
            l = l @ cal_matrix(p, q).T
        l = np.maximum(l, 0)
        if ev:                                                           # white stays white: raw headroom does the same in Lightroom
            g = 2.0 ** ev; m = np.maximum(l.max(-1, keepdims=True), 1e-9); l = l * g / (1 + (g - 1) * np.minimum(m, 1))
        if p["look"] is not None:
            l = _look(l, p["look"])
        x = np.clip(linear_to_srgb(np.clip(l, 0, 1)), 0, 1)
    c, hl, sh, wh, bk = p["tone"]; X = to_pro(x); X0 = X
    pair = 1 - q["pair"] * min(1, min(abs(hl), abs(sh)) / 40) if hl * sh < 0 else 1       # pulled together from both ends they weaken each other
    for n, a in (("hl", hl), ("sh", sh), ("wh", wh), ("bk", bk), ("contrast", c)):
        k = n + ("_p" if a > 0 else "_m")
        if a and k in C:
            g = curve(C[k], abs(a)); X = tone(X, KN + (g - KN) * pair if n in ("hl", "sh") else g, TONE[k])
    if any(p["param"]):
        sp = [0, *(t / 100 for t in p["splits"]), 1]; wa = np.interp(KN, sp, [0, .25, .5, .75, 1]); g = KN.copy()       # measured with the splits at 25 / 50 / 75
        for n, a in zip(("psh", "pdk", "plt", "phl"), p["param"]):
            if a and n in C:
                t = C[n]; m = next(iter(t)); g = g + np.interp(wa, KN, t[m] - KN) * a / m        # one sign was measured, stored as its + side
        X = by_hue(X, lambda v: np.interp(v, KN, np.maximum.accumulate(np.clip(g, 0, 1))))
    if p["curves"][0]:
        X = by_hue(X, spline(p["curves"][0]))
    if p["mono"]:                                                        # before the R/G/B curves: they may tint a black-and-white picture
        x = from_pro(X); l = srgb_to_linear(X); h, s, _ = _hsv(l); dl = _bands(h) @ np.array(p["gray"]) / 100
        y = np.clip(linear_to_srgb(np.clip((l @ _PL) * np.maximum(0, 1 + dl * np.where(dl > 0, q["lum_p"], q["lum_m"]) * s ** q["lum_pow"]), 0, 1)), 0, 1); X = np.repeat(y[..., None], 3, -1)
    if any(p["curves"][1:]):
        X = np.stack([spline(k)(X[..., i]) if k else X[..., i] for i, k in enumerate(p["curves"][1:])], -1)
    if not p["mono"] and (any(map(any, p["hsl"])) or p["sat"] or p["vib"]):
        l = srgb_to_linear(X)
        if any(map(any, p["hsl"])):
            h, s, v = _hsv(l); w = _bands(h); H, _, D = (np.array(t) / 100 for t in p["hsl"]); gap = np.diff(_C); dh = w @ (H * np.where(H > 0, gap, np.roll(gap, 1))); ds = np.array(p["hsl"][1]) / 100; ds = w @ (ds * np.where(ds > 0, q["bsat_p"], q["bsat_m"])); dl = w @ D
            v = v * np.maximum(0, 1 + dl * np.where(dl > 0, q["lum_p"], q["lum_m"]) * s ** q["lum_pow"])       # a grey never moves
            l = np.clip(_rgb(h + dh * q["hue"] * np.clip(s / .03, 0, 1), s, v), 0, 1); y = (l @ _PL)[..., None]; l = np.clip(y + (l - y) * np.maximum(0, 1 + ds)[..., None], 0, 1)
        if p["sat"]:
            y = (l @ _PL)[..., None]; l = np.clip(y + (l - y) * max(0, 1 + p["sat"] / 100 * (1 if p["sat"] < 0 else q["sat"])), 0, 1)
        if p["vib"]:
            s = _hsv(l)[1]; b = p["vib"] / 100; k = b * q["vib_p"] * (1 - s) ** q["vib_pp"] if b > 0 else b * (q["vib_m"] * (1 - s) ** q["vib_mp"] + q["vib_m0"])
            y = (l @ (_PL * (1 - q["vib_y"]) + q["vib_y"] / 3))[..., None]; l = np.clip(y + (l - y) * np.maximum(0, 1 + k)[..., None], 0, 1)
        X = np.clip(linear_to_srgb(l), 0, 1)
    if any(g[1] or g[2] for g in p["grade"]):
        v = X @ _PL; pv = .5 - p["balance"] / 100 * q["gbal"]; o = q["ge"] + q["gb"] * (p["blend"] - 50) / 50; st = lambda t: (lambda t: t * t * (3 - 2 * t))(np.clip(t, 0, 1)); d = 4 * v * (1 - v)
        a = 1 - st((v - pv + q["gs"]) / (q["gs"] + o)); b = 1 - st((pv + q["gs"] - v) / (q["gs"] + o)); W = (a, np.maximum(0, 1 - a - b), b, np.ones_like(v))
        for i, ((gh, gs, gl), w) in enumerate(zip(p["grade"], W)):
            t = _hue_rgb(gh); k = w * gl / 100 * (q["glum_g"] if i == 3 else q["glum"]) * (d if i % 2 else 1); X = X + np.maximum(k, 0)[..., None] * (1 - X * (i % 2 == 0)) + np.minimum(k, 0)[..., None] * (X if i % 2 == 0 else 1); y = (X @ _PL)[..., None]
            X = y + (X - y) * (1 - w * (gs * q["gfade"] + abs(gl) * q["glfade"]) / 100)[..., None] + (w * d)[..., None] * (t - _PL @ t) * gs / 100 * q["grade_m" if i % 2 else "grade"]
        X = np.clip(X, 0, 1)
    return x if X is X0 else from_pro(X)


def alternatives():
    """the same preset with other plausible strengths: how much the result hangs on constants that were not measured"""
    k = 1.0 if not CALIBRATED else 0.4
    tone, col = ("glum", "glfade"), ("hue", "lum_p", "lum_m", "sat", "vib_p", "vib_m", "grade", "cal_hue", "cal_satp", "cal_satm")
    return [dict(PAR, **{n: PAR[n] * (1 + s * .3 * k) for n in g}) for g in (tone, col) for s in (-1, 1)]
