"""FX: the picture effects of the camera's recipe mode "Super Heavy" (clarity, texture, dehaze, vignette, grain), made from a Lightroom preset.
File (SHARED.md): EM1MOD/HEAVY/<tag>.FXT, 8368 bytes, fxf_t of np3x/fx_core.inc. Adobe publishes no formulas: the amounts follow the open reimplementations
lightcraft (Apache-2.0) and chromaforge (GPL-3.0; described, no code taken): log-luminance detail of a guided filter for clarity, a Gaussian band for texture,
He / Sun / Tang's dark channel for dehaze, and their measurements of Lightroom's grain. K_* scale each effect once a real Lightroom export is measured."""
import math, struct, sys
import numpy as np
K_CLARITY, K_TEXTURE, K_DEHAZE, K_VIGNETTE, K_GRAIN = 1., 1., 1., 1., 1.
LOCAL, TEX, VIG, SWAP = 1, 2, 4, 8
lin = lambda v: np.where(v <= .04045, v / 12.92, ((np.maximum(v, 0) + .055) / 1.055) ** 2.4)
gam = lambda v: np.where(v <= .0031308, v * 12.92, 1.055 * np.maximum(v, 1e-9) ** (1 / 2.4) - .055)
smooth = lambda a, b, x: (lambda t: t * t * (3 - 2 * t))(np.clip((x - a) / (b - a), 0, 1))


def clarity_w(v):
    """weight of a base level 0..1 (display): full in the midtones, a third at the ends"""
    e = np.log2(np.maximum(lin(v), 1e-4) / .18); return .85 * (.35 + .65 * np.exp(-(e / 3.2) ** 2))


EPS = .8                            # EV squared, as the references
ND, NY, AIRS = 17, 33, (85, 170, 255)
slope = lambda v: 255 * (gam(np.maximum(lin(v), 1e-3) * 2 ** .05) - gam(np.maximum(lin(v), 1e-3) * 2 ** -.05)) / .1      # levels an EV


def dehaze_t(k, air):
    """(change of the level, gain of the colour) by dark channel / air (rows, both in light) and level (display); k -1..1"""
    v = np.clip(np.arange(NY) * 8 / 255., 0, 1)[None]; c, A = lin(v), air / 255.; x = np.arange(ND)[:, None] / 16; x = np.minimum(x, c / A)
    if k > 0: t = np.maximum(1 - .95 * k * (.4 + .6 * k) * x, .3); veil = np.minimum(A * (1 - t), .9 * c); f = lambda c: (c - veil) / t
    else: m = -k * .7 * (.35 + .65 * x); f = lambda c: c + (.9 * A - c) * m
    h = 1e-3 * np.maximum(c, 1e-3); g = (gam(np.clip(f(c + h), 0, None)) - gam(np.clip(f(np.maximum(c - h, 0)), 0, None))) / (gam(c + h) - gam(np.maximum(c - h, 0)))
    return (np.clip(gam(f(c)), 0, 1) - v) * 255, np.clip(g, 0, 4)


# grain of Lightroom at mid grey: standard deviation in levels, width (autocorrelation 1/2) in pixels of a 6000 px picture
def lr_grain(a, s, r):
    d = r / 100 - .5; sd = a / 100 * math.exp(2.447 + 1.386 * math.exp(-s / 19.88)) * (1 - .084 * d + 1.6384 * d * d)
    return sd, float(np.interp(s, [0, 25, 100], [.43, 1.13, 3.38])) * float(np.interp(r, [0, 50, 100], [.76, 1, 1.36]))


def settings(raw):
    g = lambda k: float(raw.get(k, 0) or 0)
    return dict(clarity=g("Clarity2012"), texture=g("Texture"), dehaze=g("Dehaze"), vig=g("PostCropVignetteAmount"), vmid=float(raw.get("PostCropVignetteMidpoint", 50) or 0), vfe=float(raw.get("PostCropVignetteFeather", 50) or 0),
                vro=g("PostCropVignetteRoundness"), grain=g("GrainAmount"), gsize=float(raw.get("GrainSize", 25) or 0), grough=float(raw.get("GrainFrequency", 50) or 0))


def pack(s, tag, swap=False):
    lv = np.arange(256) / 255.; q = lambda a, lo=-32768, hi=32767: np.clip(np.rint(a), lo, hi).astype("<i2").tobytes()
    cl, tx, dz, vg = s["clarity"] / 100 * K_CLARITY, s["texture"] / 100 * K_TEXTURE, s["dehaze"] / 100 * K_DEHAZE, s["vig"] / 100 * K_VIGNETTE
    fl = (LOCAL if cl or dz else 0) | (TEX if tx else 0) | (VIG if vg else 0) | (SWAP if swap else 0)
    hz = [dehaze_t(dz, a) if dz else (np.zeros((ND, NY)), np.ones((ND, NY))) for a in AIRS]
    r2 = np.arange(65) / 32; dist = np.sqrt(r2); st = .15 + s["vmid"] / 100 * .95; t = smooth(st, st + .05 + s["vfe"] / 100 * 1.1, dist)
    f = np.maximum(1 + vg * t, 0) ** (1 / 2.4); lift = np.zeros(65)
    if vg > 0: v = np.linspace(.1, 1, 30); z = [np.polyfit(v, gam(lin(v) * (1 - .85 * vg * k) + .85 * vg * k), 1) for k in t]; f = np.array([k[0] for k in z]); lift = np.array([k[1] for k in z]) * 255
    x = np.arange(64.); ev = x / 34; tt = tx * 1.1 * x * (1 - .6 * smooth(.4, 1.6, ev))
    gl = gs = 0
    if s["grain"]: gl, gs = camera_grain(s)
    b = struct.pack("<4BHH8x", fl, gl, gs, 0, round(256 * max(0, min(1, (s["vro"] / 100 + 1) / 2))), round(EPS * 4096)) + q(256 * (np.log2(np.maximum(lin(lv), 1e-4) / .18) + 11)) + np.rint(255 * lin(lv)).astype("u1").tobytes() + q(256 * cl * clarity_w(lv) * slope(lv))
    b += q(256 * f) + np.clip(np.rint(np.r_[lift, lift[-1]]), 0, 255).astype("u1").tobytes() + q(16 * tt) + b"".join(q(16 * h[0]) for h in hz) + b"".join(q(256 * h[1]) for h in hz)
    assert len(b) == 8352, len(b); h = 0
    for w in struct.unpack("<2088I", b): h = ((h << 1 | h >> 31) + w) & 0xffffffff
    return struct.pack("<4sIII", b"HFX1", tag, 8368, h) + b


# the camera's grain at level 118: standard deviation for strengths 1..6, width (grain_spec/v4/grain_ref.exe, E-M1 II)
CAM = {0: ([2.13, 3.84, 5.61, 7.69, 9.8, 12.57], .59), 1: ([1.31, 2.19, 3.31, 4.53, 5.84, 7.57], 1.07), 2: ([.88, 1.64, 2.18, 2.99, 3.92, 5.05], 1.68)}


def camera_grain(s):
    sd, w = lr_grain(s["grain"], s["gsize"], s["grough"]); sd *= K_GRAIN; w *= 5184 / 6000                             # Lightroom's grain keeps its size against the picture
    size = min(CAM, key=lambda k: abs(math.log(CAM[k][1] / w))); lv = min(range(6), key=lambda k: abs(math.log(CAM[size][0][k] / max(sd, .1)))); return lv + 1, size
