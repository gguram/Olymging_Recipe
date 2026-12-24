"""OMR: the E-M1 II recipe file (EM1II_COLOR_RECIPE_PLAN.md 4), NP3 <-> OMR and Lightroom preset -> OMR (PLAN_LIGHTROOM.md).

512-byte record, little-endian, then chunks [tag 4][length u32][data] that the camera never reads:
  0 'OMR1' | 4 format 1, model 125, flags (bit 0 bridge, bit 1 original NP3 inside), base picture mode (2 Natural) | 8 CRC32 of bytes 0..7 and 12..511
 12 name 20 (ASCII, NUL) | 32 bridge id, fitter version, 0, 0 | 36 mean dE x10, p95 x10, grade 'A'/'B'/'C', U x10
 40 tone highlight, shadow, mid, 0 (i8) | 44 split tone 8 (0) | 52 12 x (hue, sat, light) i8 in the camera's sector order
 88 R, G, B curve 65 x u16 (0..4095)
 478 black and white (SHARED.md): bit 0 on, 1..2 kind (tone / colour mix / mix + tint), 3 tint in the R/G/B curves | 480 3 x i16 R/G/B weights, sum 1024
 486 8 x i8 per-colour brightness | 494 Cb, Cr | 496 split tone (hue/2, sat, hue/2, sat, balance) | 501 reserved.  All 0 = colour recipe
Command line:  python omr.py FILE.NP3|.xmp|.lrtemplate [...] [-o DIR] [--no-bridge]     python omr.py FILE.OMR [...]  -> NP3
"""
import copy, glob, json, os, struct, sys, zlib
import numpy as np
from i18n import T, TM
HERE = os.path.dirname(os.path.abspath(__file__))
if HERE not in sys.path:
    sys.path.insert(0, HERE)
import omr_fit as F                                                       # noqa: E402
import nikon_model as NM                                                  # noqa: E402
import lr_preset as LP                                                    # noqa: E402
import lr_model as LM                                                     # noqa: E402
import np3 as NP                                                          # noqa: E402
from colorlib import srgb_to_lab, delta_e2000, delta_e_srgb               # noqa: E402
MODEL, FORMAT, SIZE = 125, 1, 512
MONO_SAT, MONO_SELECT = -95, 50        # Nikon: black and white at this saturation or lower, unless one colour is pushed back up (selective colour)


def natural_pixels():
    return np.load(os.path.join(HERE, "calib", "natural_pixels.npy")).astype(float) / 255


def ascii_name(s, n=19):
    return "".join(c if 0x20 < ord(c) < 0x7f else " " for c in s).strip()[:n].strip() or "RECIPE"


def file_name(s, used=()):
    """8.3 name for the card: capitals and digits, unique among `used`."""
    b = "".join(c for c in s.upper() if c.isascii() and (c.isalnum() or c == "_"))[:8] or "RECIPE"
    k, i = b, 1
    while k in used:
        i += 1; k = b[:8 - len(str(i))] + str(i)
    return k


def pack(r):
    b = bytearray(SIZE); b[0:4] = b"OMR1"; np3 = r.get("np3"); U = lambda v: max(0, min(255, int(round(v * 10))))
    b[4:8] = bytes([FORMAT, MODEL, (1 if r["bridge"] else 0) | (2 if np3 else 0), 2]); b[12:32] = ascii_name(r["name"]).encode().ljust(20, b"\0")
    b[32:36] = bytes([r["bridge"], F.FITTER_VERSION, 0, 0]); b[36:40] = bytes([U(r["mean"]), U(r["p95"]), ord(r["grade"]), U(r["U"])])
    for i in range(12):
        struct.pack_into("3b", b, 52 + 3 * i, r["hue"][i], r["sat"][i], r["light"][i])
    struct.pack_into("<195H", b, 88, *np.asarray(r["curves"], int).ravel().tolist())
    m = r.get("mono")
    if m:
        s = m["split"]; b[478] = 1 | m["kind"] << 1 | (8 if m["rgbtint"] else 0); struct.pack_into("<3h8b2B", b, 480, *m["mix"], *m["gray"], m["cb"], m["cr"])
        struct.pack_into("4Bb", b, 496, s[0] % 360 // 2, s[1], s[2] % 360 // 2, s[3], s[4])
    struct.pack_into("<I", b, 8, zlib.crc32(bytes(b[:8] + b[12:SIZE])))
    for tag, d in ((b"NP3S", np3), (b"LRXS", r.get("lr")), (b"META", json.dumps(r["meta"], ensure_ascii=False).encode() if r.get("meta") else None)):
        if d:
            b += tag + struct.pack("<I", len(d)) + d
    return bytes(b)


def unpack(b):
    """dict; ValueError with the reason when the record is not valid (same checks as the camera)."""
    if len(b) < SIZE or b[:4] != b"OMR1":
        raise ValueError("OMR 파일이 아닙니다")
    if b[4] != FORMAT or b[5] != MODEL:
        raise ValueError("다른 기종 또는 다른 버전의 OMR입니다")
    if struct.unpack_from("<I", b, 8)[0] != zlib.crc32(b[:8] + b[12:SIZE]):
        raise ValueError("파일이 손상되었습니다 (CRC)")
    c = np.array(struct.unpack_from("<195H", b, 88)).reshape(3, 65); s = np.array(struct.unpack_from("36b", b, 52)).reshape(12, 3)
    if c.max() > 4095 or np.diff(c, axis=1).min() < 0:
        raise ValueError("커브 값이 잘못되었습니다")
    if np.abs(s[:, [0, 2]]).max() > 15 or s[:, 1].min() < -10 or s[:, 1].max() > 10:
        raise ValueError("색 값이 범위를 벗어났습니다")
    m = None
    if b[478] & 1:
        w = struct.unpack_from("<3h8b2B4Bb", b, 480); m = dict(kind=b[478] >> 1 & 3, rgbtint=bool(b[478] & 8), mix=list(w[:3]), gray=list(w[3:11]), cb=w[11], cr=w[12], split=[w[13] * 2, w[14], w[15] * 2, w[16], w[17]])
        if sum(m["mix"]) != 1024 or min(m["mix"]) < F.MONO_LO or max(m["mix"]) > F.MONO_HI:
            raise ValueError("흑백 비율이 잘못되었습니다")
    r = dict(name=b[12:32].split(b"\0")[0].decode("ascii", "replace"), bridge=b[32], mean=b[36] / 10, p95=b[37] / 10, grade=chr(b[38]), U=b[39] / 10,
             hue=s[:, 0].tolist(), sat=s[:, 1].tolist(), light=s[:, 2].tolist(), curves=c, np3=None, lr=None, meta=None, mono=m); r["v"] = np.r_[s[:, 0], s[:, 2], s[:, 1]]
    p = SIZE
    while p + 8 <= len(b):
        n = struct.unpack_from("<I", b, p + 4)[0]; d = b[p + 8:p + 8 + n]
        if len(d) != n:
            break
        if b[p:p + 4] == b"NP3S":
            r["np3"] = d
        elif b[p:p + 4] == b"LRXS":
            r["lr"] = d
        elif b[p:p + 4] == b"META":
            r["meta"] = json.loads(d.decode("utf-8"))
        p += 8 + n
    return r


def nikon_mono(n):
    """(recipe without per-colour brightness, brightness per colour, split tone) for a black-and-white Nikon recipe, else None."""
    if (n.saturation or 0) > MONO_SAT or max(n.color_blender[k][1] for k in NP.BLENDER_NAMES) > MONO_SELECT:
        return None
    q = copy.deepcopy(n); q.color_blender = {k: (0, 0, 0) for k in q.color_blender}; s, h = n.grading["shadows"], n.grading["highlights"]
    return q, [n.color_blender[k][2] for k in NP.BLENDER_NAMES], [s[0], s[1], h[0], h[1], n.balance]


def lightroom_mono(p):
    """same for a Lightroom preset."""
    return (dict(p, gray=[0] * 8), p["gray"], [p["grade"][0][0], p["grade"][0][1], p["grade"][2][0], p["grade"][2][1], p["balance"]]) if p["mono"] else None


def mono_meta(r):
    return dict(mono=dict(kind=r["mono"]["kind"], mix=r["mono"]["mix"], vivid=r["mono"]["vivid"])) if r.get("mono") else {}


def from_np3(raw, name=None, bridge=True):
    """NP3/NP2/NCP bytes -> OMR dict (fit, guards, report)."""
    n = NP.parse_ncp(raw) if NP.is_ncp0100(raw) else NP.parse(raw); B = F.load_bridge() if bridge else None; px = natural_pixels()
    r = F.fit(F.target(n, B), px[::2], px[1::2]); m = nikon_mono(n)
    if m:
        r = F.fit_mono(r, F.target(n, B), F.target(m[0], B), px[::2], px[1::2], *m[1:])
    r["U"] = F.uncertainty(n, px[1:8000:2], B); r["bridge"] = B.id if B else 0; r["np3"] = bytes(raw); r["name"] = ascii_name(name or n.name or "RECIPE")
    r["meta"] = dict(grade=r["grade"], mean=round(r["mean"], 2), p95=round(r["p95"], 2), U=round(r["U"], 2), low_confidence=r["U"] > 2, notes=r["notes"], guards={k: [round(a, 2), round(b, 2), o] for k, (a, b, o) in r["guards"].items()}, **mono_meta(r)); return r


_RO = ("g kk n d tt r m b pp s ss  j jj ch k t p h".split(" "), "a ae ya yae eo e yeo ye o wa wae oe yo u wo we wi yu eu ui i".split(), " k k k n n n t l l l l l l l l m p p t t ng t t k t p t".split(" "))


def roman(s):
    """Hangul -> Latin letters, so that the camera (ASCII only) shows a readable name"""
    o = ""
    for c in s:
        k = ord(c) - 0xAC00; o += _RO[0][k // 588] + _RO[1][k % 588 // 28] + _RO[2][k % 28] if 0 <= k < 11172 else c
    return o


def from_lightroom(raw, name=None):
    """Lightroom preset bytes -> OMR dict.  Target: the preset's own effect on the camera's Natural colour (no Nikon bridge)."""
    p = LP.parse(raw, name or ""); px = natural_pixels(); T = lambda x: LM.render(p, x); r = F.fit(T, px[::2], px[1::2]); h = px[1:8000:2]; b = T(h); m = lightroom_mono(p)
    if m:
        r = F.fit_mono(r, T, lambda x: LM.render(m[0], x), px[::2], px[1::2], *m[1:])
    r["U"] = float(max(delta_e_srgb(b, LM.render(p, h, a)).mean() for a in LM.alternatives())); r["bridge"] = 0; r["np3"] = None; r["lr"] = bytes(raw); r["preset"] = p; r["name"] = ascii_name(roman(name or p["name"] or "PRESET"))
    r["meta"] = dict(source="lightroom", calibrated=LM.CALIBRATED, grade=r["grade"], mean=round(r["mean"], 2), p95=round(r["p95"], 2), U=round(r["U"], 2), low_confidence=r["U"] > 2, notes=r["notes"], advice=p["advice"], omitted=p["omitted"], warn=p["warn"],
                     guards={k: [round(a, 2), round(b, 2), bool(o)] for k, (a, b, o) in r["guards"].items()}, **mono_meta(r)); return r


NIKON_EXT, LR_EXT = (".np3", ".np2", ".ncp"), LP.EXT


def is_lightroom(raw):
    return raw[:4] not in (b"OMR1", b"NCP\0") and (b"camera-raw-settings" in raw or raw.lstrip(b"\xef\xbb\xbf \r\n\t")[:1] == b"<" or raw.lstrip(b"\xef\xbb\xbf \r\n\t")[:3] in (b"s =", b"s={"))


def card_name(stem, raw, used=()):
    return file_name(roman(stem) if is_lightroom(raw) else stem, used)


def from_file(raw, name=None, bridge=True):
    return from_lightroom(raw, name) if is_lightroom(raw) else from_np3(raw, bridge=bridge)


def target_of(raw, bridge=True):
    """rgb -> wanted rgb, for previews"""
    if is_lightroom(raw):
        p = LP.parse(raw); f = lambda x: LM.render(p, x); m = lightroom_mono(p); return F.mono_target(f, lambda x: LM.render(m[0], x))[0] if m else f
    n = NP.parse_ncp(raw) if NP.is_ncp0100(raw) else NP.parse(raw); B = F.load_bridge() if bridge else None; m = nikon_mono(n); f = F.target(n, B)
    return F.mono_target(f, F.target(m[0], B))[0] if m else f


def to_np3(r):
    """(NP3 bytes, residual dE or 0.0 for the embedded original)."""
    if r.get("np3"):
        return r["np3"], 0.0
    import engine as E
    B = F.load_bridge() if r["bridge"] else (lambda x: x); px = natural_pixels()[:9000:3]; x, w = F.colour_set(px, 1200); u = B(x); mono = bool(r.get("mono")); T = srgb_to_lab(F.camera(x, r)); sw = np.sqrt(w / w.sum())[:, None] * F._lab_w(T)
    KX = np.array([0, 14, 30, 50, 75, 105, 140, 180, 220, 255]); g = np.repeat(np.linspace(0, 1, 200)[:, None], 3, 1); gy = F.camera(g, r) @ NM.LUMA; gx = B(g) @ NM.LUMA
    y0 = np.interp(KX / 255, gx, gy) * 255; scale = np.r_[np.full(25, 25.0), np.full(9, 25.0), np.full(10, 12.0)]

    def nik(v):
        n = NP.NP3(); n.contrast = n.highlights = n.shadows = n.white_level = n.black_level = 0; n.saturation = v[0]
        for i, k in enumerate(NP.BLENDER_NAMES):
            n.color_blender[k] = tuple(v[1 + 3 * i:4 + 3 * i])
        for i, z in enumerate(("shadows", "midtone", "highlights")):
            a, b, l = v[25 + 3 * i:28 + 3 * i]; n.grading[z] = (np.degrees(np.arctan2(b, a)) % 360, np.hypot(a, b), l)
        n.tone_curve = NP.ToneCurve([], E.points_to_raw_f(KX, v[34:])); return n

    def lim(v):                                                          # black and white must still be one when the NP3 is converted again
        v = v.copy(); v[:25] = np.clip(v[:25], -100, 100)
        if mono:
            v[0] = -100; v[2:25:3] = np.minimum(v[2:25:3], MONO_SELECT)
        return v

    def rnd(v):
        v = lim(v); v[:25] = np.rint(v[:25]); v[34:] = np.rint(np.clip(v[34:], 0, 255)); return v
    res = lambda v: np.concatenate([((srgb_to_lab(NM.render(nik(v), u)) - T) * sw).ravel(), 0.0015 * v[:34], 10 * np.maximum(0, np.abs(v[:25]) - 100) / 100, 10 * np.minimum(0, np.diff(v[34:])) / 255])
    v = lim(np.r_[np.zeros(34), y0]); e = res(v); f = e @ e; lam = 1e-2
    for _ in range(25):
        J = np.stack([(res(v + d) - e) / 2.0 for d in np.eye(44) * 2.0], 1); H = J.T @ J; q = J.T @ e; ok = False
        for _ in range(7):
            nv = v - np.linalg.solve(H + lam * np.diag(np.diag(H) + 1e-8), q) ; nv = lim(nv); ne = res(nv); nf = ne @ ne
            if nf < f:
                ok = f - nf > 1e-5 * f; v, e, f, lam = nv, ne, nf, lam / 4; break
            lam *= 6
        if not ok:
            break
    v = rnd(v); n = nik(v); p = E.to_params(E.vanilla()); p.update(name=r["name"], saturation=int(v[0]), has_curve=True, curve=[int(t) for t in n.tone_curve.raw], curve_points=[[int(a), int(b)] for a, b in zip(KX, v[34:])])
    for k in NP.BLENDER_NAMES:
        p["blender"][k] = [int(t) for t in n.color_blender[k]]
    for z, t in n.grading.items():
        p["grading"][z] = [int(round(t[0])) % 360, int(round(min(100, t[1]))), int(round(np.clip(t[2], -100, 100)))]
    b, chk = E.build_bytes(E.vanilla(), p); h = natural_pixels()[1:6000:3]
    return b, float(delta_e_srgb(NM.render(chk, B(h)), F.camera(h, r)).mean())


def report(r):
    m = r["meta"]; t = [T("%s  등급 %s  평균 ΔE %.2f  p95 %.2f") % (r["name"], r["grade"], m["mean"], m["p95"])]
    if r.get("mono"):
        t.append(T("흑백 (%s), R/G/B 비율 %d/%d/%d") % ((T(("톤만", "색별 밝기", "색별 밝기와 색조")[r["mono"]["kind"]]),) + tuple(r["mono"]["mix"])))
    if m.get("source") == "lightroom":
        t += ["%s: %s" % (k, ", ".join(TM(x) for x in m[q])) for k, q in ((T("카메라에서 직접 설정"), "advice"), (T("반영 못 함"), "omitted"), (T("주의"), "warn")) if m[q]]
        if m["low_confidence"]:
            t.append(T("신뢰도 낮음: 효과가 강해 라이트룸과 차이가 클 수 있음 (U %.1f)") % m["U"])
    elif m["low_confidence"]:
        t.append(T("신뢰도 낮음: 니콘 계산식 가정에 민감한 레시피 (U %.1f)") % m["U"])
    t += [T("주의") + ": " + TM(k) for k, (_, _, o) in m["guards"].items() if not o] + [TM(x) for x in m["notes"]]; return "\n  ".join(t)


def main(a):
    out = None; bridge = "--no-bridge" not in a; a = [x for x in a if x != "--no-bridge"]
    if "-o" in a:
        i = a.index("-o"); out = a[i + 1]; del a[i:i + 2]; os.makedirs(out, exist_ok=True)
    used = set()
    for p in [q for x in a for q in (sorted(glob.glob(x)) or [x])]:
        d = out or os.path.dirname(os.path.abspath(p)); raw = open(p, "rb").read(); stem = os.path.splitext(os.path.basename(p))[0]
        if raw[:4] == b"OMR1":
            r = unpack(raw); b, e = to_np3(r); q = os.path.join(d, stem + ".NP3"); print(q, "원본 그대로" if r["np3"] else "역변환, 잔차 ΔE %.2f" % e)
        else:
            r = from_file(raw, stem, bridge); k = card_name(stem, raw, used); used.add(k); b = pack(r); q = os.path.join(d, k + ".OMR"); print(q, "\n " + report(r))
        open(q, "wb").write(b)


if __name__ == "__main__":
    main(sys.argv[1:])
