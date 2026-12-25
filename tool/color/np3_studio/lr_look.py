"""profiles (Look) of the owner's own Lightroom that a preset asks for: rgb -> rgb of preset + profile"""
import glob, os, re, sys
import omr
import lr_preset as LP, lr_model as LM
_I = None
def looks():
    global _I
    if _I is None:
        d = {}
        for f in glob.glob(os.path.expandvars(r"%LOCALAPPDATA%\Adobe\Lightroom CC\Data\*\cr_settings\*.xmp")) + [f for d in ("C", "D", "E") for r in ("Program Files\\Adobe\\Adobe Lightroom CC", "Tools\\Adobe Lightroom CC") for f in glob.glob(d + ":\\" + r + "\\Resources\\Settings\\Adobe\\Profiles\\*\\*.xmp")]:
            try: b = open(f, "rb").read()
            except OSError: continue
            if b'PresetType="Look"' not in b[:3000000]: continue
            try: r = LP.read_xmp(b)
            except Exception: continue
            n = r.get("Name"); n = next((x for x in n if x), "") if isinstance(n, list) else n
            d.setdefault(n, b)
        _I = d
    return _I
import struct, numpy as np
PRIM = {0: [[.4124564, .3575761, .1804375], [.2126729, .7151522, .0721750], [.0193339, .1191920, .9503041]],
        1: [[.5767309, .1855540, .1881852], [.2973769, .6273491, .0752741], [.0270343, .0706872, .9911085]],
        2: [[.7976749, .1351917, .0313534], [.2880402, .7118741, .0000857], [0, 0, .8252100]]}
def rgb_table(d):
    """dng_rgb_table: 3D, u16 offsets from no change; primaries, gamma, gamut, min / max amount"""
    k, v, dim, n = struct.unpack_from("<4I", d)
    if k != 1 or dim != 3 or not 2 <= n <= 32: raise ValueError("table %s" % ((k, v, dim, n),))
    a = np.frombuffer(d, "<u2", 3 * n ** 3, 16).reshape(n, n, n, 3).astype(np.int64); nop = (np.arange(n) * 65535 + (n >> 1)) // (n - 1); g = np.stack(np.meshgrid(nop, nop, nop, indexing="ij"), -1)
    return ((a + g) & 65535) / 65535, struct.unpack_from("<3I2d", d, 16 + 6 * n ** 3)
def trilin(T, x):
    n = len(T); q = np.clip(x, 0, 1) * (n - 1); i = np.minimum(q.astype(int), n - 2); f = q - i; o = 0
    for c in np.ndindex(2, 2, 2): o = o + T[i[:, 0] + c[0], i[:, 1] + c[1], i[:, 2] + c[2]] * np.prod(np.where(c, f, 1 - f), 1)[:, None]
    return o
ENC = {0: (lambda v: v, lambda v: v), 1: (lambda v: np.where(v <= .0031308, 12.92 * v, 1.055 * np.maximum(v, 1e-9) ** (1 / 2.4) - .055), lambda v: np.where(v <= .04045, v / 12.92, ((v + .055) / 1.055) ** 2.4)),
       2: (lambda v: v ** (1 / 1.8), lambda v: v ** 1.8), 3: (lambda v: v ** (1 / 2.2), lambda v: v ** 2.2)}
_W = np.array([.95047, 1, 1.08883]); _W5 = np.array([.96422, 1, .82521]); _B = np.array([[.8951, .2664, -.1614], [-.7502, 1.7135, .0367], [.0389, -.0685, 1.0296]])
_AD = np.linalg.inv(_B) @ np.diag((_B @ _W5) / (_B @ _W)) @ _B
def table_fn(b, amount):
    r = LP.read_xmp(b); t = r.get("RGBTable")
    if not t: return None
    T, (pr, ga, gm, lo, hi) = rgb_table(LP.decode_table(r["Table_" + t])); w = LP._f(r, "RGBTableAmount", 1.0) * amount
    P = np.array(PRIM[pr]); S = np.array(PRIM[0]); S = _AD @ S if pr == 2 else S; m = np.linalg.inv(P) @ S; mi = np.linalg.inv(m); e, d = ENC[ga]
    def f(x):
        v = e(np.clip(ENC[1][1](np.asarray(x, float)) @ m.T, 0, 1)); v = np.clip(v + w * (trilin(T, v) - v), 0, 1); return ENC[1][0](np.clip(d(v) @ mi.T, 0, 1))
    f.info = (len(T), pr, ga, gm, lo, hi, w); return f
def strip_common(b):
    """the profile without the Adobe Color base table: the pictures (and the camera) have a finished base already"""
    q = LP.parse(b)
    if LP.read_xmp(b).get("LookTable") == "E1095149FDB39D7A057BAB208837E2E1": q["look"] = None
    return q
def wanted(raw):
    r = LP.read_xmp(raw) if raw[:3] != b"s =" else LP.read_lrtemplate(raw); k = r.get("Look"); return (k.get("Name"), LP._f(k, "Amount", 1.0)) if isinstance(k, dict) else (None, 1)
