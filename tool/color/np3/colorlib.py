"""colorlib.py - small shared colour helpers (numpy only): sRGB<->Lab, CIEDE2000,
HSL/HSV conversions, 257-point table helpers.  Input/outputs are float sRGB 0..1."""
import numpy as np


def srgb_to_linear(c):
    c = np.asarray(c, float)
    return np.where(c <= 0.04045, c / 12.92, ((c + 0.055) / 1.055) ** 2.4)


def linear_to_srgb(c):
    c = np.clip(np.asarray(c, float), 0, 1)
    return np.where(c <= 0.0031308, c * 12.92, 1.055 * c ** (1 / 2.4) - 0.055)


_M = np.array([[0.4124564, 0.3575761, 0.1804375],
               [0.2126729, 0.7151522, 0.0721750],
               [0.0193339, 0.1191920, 0.9503041]])
_WP = np.array([0.95047, 1.0, 1.08883])


def srgb_to_lab(rgb):
    xyz = srgb_to_linear(rgb) @ _M.T / _WP
    f = np.where(xyz > 216 / 24389, np.cbrt(xyz), (24389 / 27 * xyz + 16) / 116)
    return np.stack([116 * f[..., 1] - 16, 500 * (f[..., 0] - f[..., 1]), 200 * (f[..., 1] - f[..., 2])], -1)


def delta_e2000(lab1, lab2):
    """CIEDE2000 (Sharma 2005), arrays [...,3]."""
    L1, a1, b1 = lab1[..., 0], lab1[..., 1], lab1[..., 2]
    L2, a2, b2 = lab2[..., 0], lab2[..., 1], lab2[..., 2]
    C1, C2 = np.hypot(a1, b1), np.hypot(a2, b2)
    Cm = (C1 + C2) / 2
    G = 0.5 * (1 - np.sqrt(Cm ** 7 / (Cm ** 7 + 25.0 ** 7)))
    a1p, a2p = (1 + G) * a1, (1 + G) * a2
    C1p, C2p = np.hypot(a1p, b1), np.hypot(a2p, b2)
    h1 = np.degrees(np.arctan2(b1, a1p)) % 360
    h2 = np.degrees(np.arctan2(b2, a2p)) % 360
    dL, dC = L2 - L1, C2p - C1p
    dh = h2 - h1
    dh = np.where(dh > 180, dh - 360, np.where(dh < -180, dh + 360, dh))
    dh = np.where(C1p * C2p == 0, 0, dh)
    dH = 2 * np.sqrt(C1p * C2p) * np.sin(np.radians(dh / 2))
    Lm, Cpm = (L1 + L2) / 2, (C1p + C2p) / 2
    hs = h1 + h2
    hm = np.where(np.abs(h1 - h2) <= 180, hs / 2, np.where(hs < 360, (hs + 360) / 2, (hs - 360) / 2))
    hm = np.where(C1p * C2p == 0, hs, hm)
    T = (1 - 0.17 * np.cos(np.radians(hm - 30)) + 0.24 * np.cos(np.radians(2 * hm))
         + 0.32 * np.cos(np.radians(3 * hm + 6)) - 0.20 * np.cos(np.radians(4 * hm - 63)))
    dth = 30 * np.exp(-(((hm - 275) / 25) ** 2))
    Rc = 2 * np.sqrt(Cpm ** 7 / (Cpm ** 7 + 25.0 ** 7))
    Sl = 1 + 0.015 * (Lm - 50) ** 2 / np.sqrt(20 + (Lm - 50) ** 2)
    Sc, Sh = 1 + 0.045 * Cpm, 1 + 0.015 * Cpm * T
    Rt = -np.sin(np.radians(2 * dth)) * Rc
    return np.sqrt((dL / Sl) ** 2 + (dC / Sc) ** 2 + (dH / Sh) ** 2 + Rt * (dC / Sc) * (dH / Sh))


def delta_e_srgb(a, b):
    return delta_e2000(srgb_to_lab(a), srgb_to_lab(b))


def rgb_to_hsv(rgb):
    """h in 0..1, s, v - same definition as the vendor Quasi preview model."""
    mx, mn = rgb.max(-1), rgb.min(-1)
    d = mx - mn
    safe = np.where(d > 1e-12, d, 1)
    r, g, b = rgb[..., 0], rgb[..., 1], rgb[..., 2]
    w = rgb.argmax(-1)
    h = np.where(w == 0, (g - b) / safe, np.where(w == 1, (b - r) / safe + 2, (r - g) / safe + 4)) / 6
    h = np.where(d > 1e-12, h % 1, 0)
    s = np.divide(d, mx, out=np.zeros_like(mx), where=mx > 1e-12)
    return h, s, mx


def hsv_to_rgb(h, s, v):
    k = np.mod(np.floor(h * 6).astype(int), 6)
    f = h * 6 - np.floor(h * 6)
    p, q, t = v * (1 - s), v * (1 - s * f), v * (1 - s * (1 - f))
    ch = ((v, t, p), (q, v, p), (p, v, t), (p, q, v), (t, p, v), (v, p, q))
    return np.stack([np.choose(k, [c[i] for c in ch]) for i in range(3)], -1)


def rgb_to_hsl(rgb):
    r, g, b = rgb[..., 0], rgb[..., 1], rgb[..., 2]
    mx, mn = rgb.max(-1), rgb.min(-1)
    d = mx - mn
    l = 0.5 * (mx + mn)
    s = np.where(d < 1e-8, 0.0, d / np.maximum(1 - np.abs(2 * l - 1), 1e-8))
    safe = np.where(d < 1e-8, 1, d)
    h = np.where(mx == r, ((g - b) / safe) % 6, np.where(mx == g, (b - r) / safe + 2, (r - g) / safe + 4)) * 60
    h = np.where(d < 1e-8, 0, h)
    return h % 360, np.clip(s, 0, 1), np.clip(l, 0, 1)


def hsl_to_rgb(h, s, l):
    c = (1 - np.abs(2 * l - 1)) * np.clip(s, 0, 1)
    hp = (h % 360) / 60
    x = c * (1 - np.abs(hp % 2 - 1))
    m = np.clip(l, 0, 1) - c / 2
    z = np.zeros_like(c)
    r1 = np.select([hp < 1, hp < 2, hp < 3, hp < 4, hp < 5], [c, x, z, z, x], c)
    g1 = np.select([hp < 1, hp < 2, hp < 3, hp < 4, hp < 5], [x, c, c, x, z], z)
    b1 = np.select([hp < 1, hp < 2, hp < 3, hp < 4, hp < 5], [z, z, x, c, c], x)
    return np.clip(np.stack([r1 + m, g1 + m, b1 + m], -1), 0, 1)


LUMA = np.array([0.2126, 0.7152, 0.0722])
