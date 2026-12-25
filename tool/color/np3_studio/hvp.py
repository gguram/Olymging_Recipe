"""HVP1: a recipe's own arithmetic for the camera's modes Heavy and Super Heavy (np3x/hp_core.inc makes the 18,513-colour table from it).
The stages of lr_model.render / nikon_model.render as a list of steps and 65-point curves; nothing here is a picture or a table of colours,
only TAB (a Lightroom profile that is itself a table). 32768 = 1. python hvp.py --tables FILE writes the constants hp_core.inc needs."""
import struct, sys
import numpy as np
import hvt, omr as O
LM, LP, F, NM, NP = O.LM, O.LP, O.F, O.NM, O.NP
from colorlib import linear_to_srgb, srgb_to_linear, srgb_to_lab, LUMA
import np3_render as R
END, CH, HUE, ADD, MUL, WB, DEC, ENC, MAT, EV, GRAY, HSL, SAT, GRADE, LAB, NTONE, NHSL, NGRADE, RST, ACC, LADD, TAB, CLIP = range(23)
G = np.linspace(0, 1, 65); q15 = lambda v: np.clip(np.rint(np.asarray(v, float) * 32768), -32768, 32767).astype(int); I = lambda v, s: [int(x) for x in np.clip(np.rint(np.ravel(v) * s), -32768, 32767)]


class Prog:
    def __init__(self):
        self.c, self.w, self.f, self.last = [], [], None, None

    def curve(self, y, scale=32768):
        c = np.clip(np.rint(np.asarray(y, float) * scale), 0, 65535).astype("<u2").tobytes()
        if c not in self.c:
            self.c.append(c)
        return self.c.index(c)

    def op(self, *a):
        self.flush()
        if a[0] == DEC and self.last == ENC:                                # coded and back: only its limits are left
            self.w[-1] = CLIP
        else:
            self.w += [int(v) for v in a]
        self.last = a[0]

    def hue(self, f):                                                       # curves in a row that keep the hue are one curve
        g = self.f; self.f = f if g is None else lambda v: f(g(v))

    def flush(self):
        if self.f is not None:
            f, self.f = self.f, None; self.op(HUE, self.curve(f(G)))

    def mat(self, m):
        self.op(MAT, *I(m, 4096))

    def bytes(self, tag):
        self.op(END); assert len(self.c) <= 24
        b = struct.pack("<4H", len(self.c), len(self.w), 0, 0) + b"".join(self.c) + struct.pack("<%dH" % len(self.w), *[v & 65535 for v in self.w]); b += bytes(-len(b) % 4)
        return b"HVP1" + struct.pack("<3I", tag, 16 + len(b), hvt.fnv(b)) + b


def _places(c):
    return [int(v) for v in np.rint(np.asarray(c) / 360 * 49152)]


def lightroom(g, p):
    """lr_model.render(p, .)"""
    q, C = LM.PAR, LM.CUR; cal = any(p["cal"][1:]); ev = max(-LM.EV_MAX, min(LM.EV_MAX, p["ev"]))
    if ev or cal or any(p["wb"]):
        g.op(*([WB, *I(LM.wb_matrix(p, q), 4096)] if any(p["wb"]) else [DEC]))
        if cal:
            g.mat(LM.cal_matrix(p, q))
        if ev:
            g.op(EV, round(2 ** ev * 4096))
        g.op(ENC)
    if p["look"] is not None:
        table(g, lambda x: linear_to_srgb(np.clip(LM._look(srgb_to_linear(x), p["look"]), 0, 1)), g.n)
    g.flush(); n0 = list(g.w), g.last; g.op(DEC); g.mat(LM._T); g.op(ENC); n1 = len(g.w); c, hl, sh, wh, bk = p["tone"]
    pair = 1 - q["pair"] * min(1, min(abs(hl), abs(sh)) / 40) if hl * sh < 0 else 1
    for n, a in (("hl", hl), ("sh", sh), ("wh", wh), ("bk", bk), ("contrast", c)):
        k = n + ("_p" if a > 0 else "_m")
        if a and k in C:
            t = LM.curve(C[k], abs(a)); t = LM.KN + (t - LM.KN) * pair if n in ("hl", "sh") else t; f = lambda v, t=t: np.interp(v, LM.KN, t); m = LM.TONE[k]
            if m == "hue":
                g.hue(f)
            else:
                g.flush(); i = g.curve(f(G)); g.op(*((CH, i, i, i) if m == "ch" else (ADD if m == "add" else MUL, i)))
    if any(p["param"]):
        sp = [0, *(t / 100 for t in p["splits"]), 1]; wa = np.interp(LM.KN, sp, [0, .25, .5, .75, 1]); t = LM.KN.copy()
        for n, a in zip(("psh", "pdk", "plt", "phl"), p["param"]):
            if a and n in C:
                m = next(iter(C[n])); t = t + np.interp(wa, LM.KN, C[n][m] - LM.KN) * a / m
        t = np.maximum.accumulate(np.clip(t, 0, 1)); g.hue(lambda v, t=t: np.interp(v, LM.KN, t))
    if p["curves"][0]:
        g.hue(LM.spline(p["curves"][0]))
    P = _places(LM._C); sp = lambda: g.curve(G ** q["lum_pow"])
    if p["mono"]:
        a = np.array(p["gray"]) / 100; g.flush(); g.op(GRAY, *P, *I(np.r_[a, a[0]], 8192), *I([q["lum_p"], q["lum_m"]], 8192), sp())
    if any(p["curves"][1:]):
        g.flush(); g.op(CH, *[g.curve(LM.spline(k)(G) if k else G) for k in p["curves"][1:]])
    if not p["mono"] and (any(map(any, p["hsl"])) or p["sat"] or p["vib"]):
        g.op(DEC)
        if any(map(any, p["hsl"])):
            H, S, D = (np.array(t) / 100 for t in p["hsl"]); gap = np.diff(LM._C); H = H * np.where(H > 0, gap, np.roll(gap, 1)) * q["hue"]; S = S * np.where(S > 0, q["bsat_p"], q["bsat_m"]); wr = lambda v: np.r_[v, v[0]]
            g.op(HSL, *P, *I(wr(H) / 360, 49152), *I(wr(S), 8192), *I(wr(D), 8192), *I([q["lum_p"], q["lum_m"]], 8192), sp())
        if p["sat"]:
            g.op(SAT, *I(LM._PL, 32768), -1, round(8192 * max(0, 1 + p["sat"] / 100 * (1 if p["sat"] < 0 else q["sat"]))))
        if p["vib"]:
            b = p["vib"] / 100; k = b * q["vib_p"] * (1 - G) ** q["vib_pp"] if b > 0 else b * (q["vib_m"] * (1 - G) ** q["vib_mp"] + q["vib_m0"])
            g.op(SAT, *I(LM._PL * (1 - q["vib_y"]) + q["vib_y"] / 3, 32768), g.curve(np.maximum(0, 1 + k), 8192), 0)
        g.op(ENC)
    if any(z[1] or z[2] for z in p["grade"]):
        pv = .5 - p["balance"] / 100 * q["gbal"]; o = q["ge"] + q["gb"] * (p["blend"] - 50) / 50; st = lambda t: (lambda t: t * t * (3 - 2 * t))(np.clip(t, 0, 1)); g.flush()
        a = g.curve(1 - st((G - pv + q["gs"]) / (q["gs"] + o))); b = g.curve(1 - st((pv + q["gs"] - G) / (q["gs"] + o))); z = []
        for i, (gh, gs, gl) in enumerate(p["grade"]):
            t = LM._hue_rgb(gh); t = (t - LM._PL @ t) * gs / 100 * q["grade_m" if i % 2 else "grade"]
            if gs or gl:
                z += [i, *I(gl / 100 * (q["glum_g"] if i == 3 else q["glum"]), 32768), *I((gs * q["gfade"] + abs(gl) * q["glfade"]) / 100, 32768), *I(t, 32768)]
        g.op(GRADE, a, b, len(z) // 6, *z)
    g.flush()
    if len(g.w) == n1:                                                      # nothing in ProPhoto
        g.w, g.last = n0
    else:
        g.op(DEC); g.mat(LM._TI); g.op(ENC)


def table(g, t, n):
    """an rgb -> rgb table on the coded colour, n places each way, what it adds in signed bytes"""
    a = np.linspace(0, 1, n); x = np.stack(np.meshgrid(a, a, a, indexing="ij"), -1).reshape(-1, 3); d = (np.clip(t(x), 0, 1) - x) * 32768; s = max(1, int(np.ceil(np.abs(d).max() / 127 * 256 / 256)))
    b = np.clip(np.rint(d / s), -127, 127).astype(np.int8).tobytes(); b += bytes(len(b) & 1); g.op(TAB, n, s, *struct.unpack("<%dh" % (len(b) // 2), b))


def _nikon(g, n, bridge):
    p = NM.PAR
    if bridge is not None:
        lab = lambda f: 116 * f - 16; g.op(DEC); fy = lambda l: (l + 16) / 116
        g.op(LAB, g.curve(fy(bridge.L(np.clip(lab(G), 0, 100)))), round(bridge.c * 4096)); g.op(ENC)
    f = NM.tone(n, p); g.op(NTONE, g.curve(f(G)), round(p["alpha"] * 16384))
    cb = np.array([n.color_blender[k] for k in R.BLENDER_NAMES], float) / 100; sat = n.saturation / 100; sm = max(0., 1 + (p["sat_up"] if sat > 0 else .85) * sat)
    if cb.any() or sm != 1:
        h = np.linspace(0, 360, 37) if cb.any() else np.array([0, 360.]); w = R.blender_weights(h % 360)
        g.op(NHSL, len(h) - 1, *_places(h), *I(w @ cb[:, 0] * R.HUE_SHIFT_DEG / 360, 49152), *I(sm * np.maximum(0, 1 + w @ cb[:, 1] * R.CHROMA_GAIN), 8192), *I(w @ cb[:, 2] * R.BRIGHT_GAIN, 32768))
    z = []; W = R._zone_weights(G, n.blending, n.balance); d = (1 - p["g_shape"]) + p["g_shape"] * np.clip(4 * G * (1 - G), 0, 1)
    for wz, k in zip(W, ("shadows", "midtone", "highlights")):
        gh, c, b = n.grading[k]
        if c or b:
            z += [g.curve(wz * d), *I(R.grading_tint(gh, c, 0) * p["g_chroma"] / .18 + b / 100 * p["g_bright"], 32768)]
    if z:
        g.op(NGRADE, len(z) // 4, *z)


class Bridge:
    """omr_fit.load_bridge's two parts"""
    def __init__(self, path=None):
        import json; d = json.load(open(path or F.BRIDGE_FILE, encoding="utf-8")); self.L, self.c = F.PchipLite(d["knots"], d["L"]), d["chroma"]


def nikon(g, n, bridge):
    B = Bridge() if bridge else None; m = O.nikon_mono(n)
    if not m:
        return _nikon(g, n, B)
    f = F.target(n, F.load_bridge() if bridge else None); c = F.mono_target(f, F.target(m[0], F.load_bridge() if bridge else None))[1]; k = [g.curve(F.expand(c)[i][::4] / 4095) for i in range(3)]; mix = np.tile(F.MONO_BASE / 1024, (3, 1))
    if any(m[1]):                                                            # what the colours' own brightness adds
        l = g.curve(F._light(G) / 100); _nikon(g, n, B); g.op(ACC, l, 1); g.op(RST); _nikon(g, m[0], B); g.op(ACC, l, -1); g.op(RST)
    g.op(DEC); g.mat(mix); g.op(ENC)
    if any(m[1]):
        t = np.linspace(0, 1, 2049); L = np.maximum.accumulate(F._light(F._toned(t, c) @ F._Y)) + np.arange(2049) * 1e-9; g.op(LADD, g.curve(np.interp(G, t, L) / 100), g.curve(np.interp(G * 100, L, t)))
    g.op(CH, *k)


def program(omr):
    """(HVP1 bytes, note) of an OMR file with its original inside, or (None, "")"""
    for n in (17, 13, 11, 9):
        b, note = _program(omr, n)
        if not b or len(b) <= MAX:
            return b, note
    raise ValueError("too much for the camera")


def _program(omr, n):
    r = O.unpack(omr); g = Prog(); g.n = n; tag = hvt.fnv(hvt.record(omr)); note = ""
    if r["lr"]:
        note = _profile(g, r["lr"])
        lightroom(g, LP.parse(r["lr"]))
    elif r["np3"]:
        nikon(g, NP.parse_ncp(r["np3"]) if NP.is_ncp0100(r["np3"]) else NP.parse(r["np3"]), bool(r["bridge"]))
    else:
        return None, ""
    return g.bytes(tag), note


MAX = 20480                                                                # MAX: hp_core.inc HP_MAX


def _profile(g, raw):
    """a preset that names a Lightroom profile: its effect, from the user's own Lightroom when it is on this PC"""
    import lr_look as L
    n, am = L.wanted(raw)
    if not n or n.startswith("Adobe "):
        return ""
    b = L.looks().get(n)
    if not b:
        return "profile %s not on this PC" % n
    try:
        q, t = L.strip_common(b), L.table_fn(b, am)
    except Exception as e:  # noqa
        return "profile not read (%s)" % e
    lightroom(g, q)
    if t:
        table(g, t, g.n)
    return ""


def constants():
    a = lambda n, t, v: "static const %s %s[%d] = { %s };\n" % (t, n, len(v), ", ".join(map(str, v))); u = lambda v: [int(x) for x in np.rint(v * 32768)]; M = hvt.F_M if hasattr(hvt, "F_M") else __import__("colorlib")
    X = M._M / M._WP[:, None]
    return ("/* made by np3_studio/hvp.py --tables */\n" + a("hp_dt", "u16", u(srgb_to_linear(np.arange(257) / 256))) + a("hp_e0", "u16", u(linear_to_srgb(np.arange(129) / 2048))) + a("hp_e1", "u16", u(linear_to_srgb(np.arange(16, 257) / 256)))
            + a("hp_pl", "s16", I(LM._PL, 32768)) + a("hp_lu", "s16", I(LUMA, 32768)) + a("hp_xy", "s16", I(X, 4096)) + a("hp_yx", "s16", I(np.linalg.inv(X), 4096)))


if __name__ == "__main__":
    if sys.argv[1] == "--tables":
        open(sys.argv[2], "w", newline="\n").write(constants())
    else:
        for p in sys.argv[1:]:
            b = program(open(p, "rb").read())[0]; print(p, len(b) if b else None)
