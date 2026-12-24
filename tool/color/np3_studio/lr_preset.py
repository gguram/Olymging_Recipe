"""Lightroom / Camera Raw preset files (.xmp, .lrtemplate) -> plain dict of develop values. Standard library + numpy.

Key names and the PV2003 -> PV2012 mapping follow HenriVSL/Photo-Editor (MIT); the table text encoding follows
alfanick/mini-film rgb_table.rs (MIT).  Files come from anywhere: no DTDs, no entities, size limit, data-only Lua reader."""
import re, struct, zlib
import xml.etree.ElementTree as ET
import numpy as np
CRS, RDF = "{http://ns.adobe.com/camera-raw-settings/1.0/}", "{http://www.w3.org/1999/02/22-rdf-syntax-ns#}"
BANDS = ("Red", "Orange", "Yellow", "Green", "Aqua", "Blue", "Purple", "Magenta")
MAX_BYTES = 24 << 20
EXT = (".xmp", ".lrtemplate")
_A85 = {c: i for i, c in enumerate("0123456789abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ.-:+=^!/*?`'|()[]{}@%$#")}


# ------------------------------------------------------------------------------------------------ readers
def _node(e, out):
    """one rdf:Description: attributes and children -> {key: str | list | dict}"""
    for k, v in e.attrib.items():
        if k.startswith(CRS):
            out[k[len(CRS):]] = v
    for c in e:
        if not c.tag.startswith(CRS):
            continue
        k = c.tag[len(CRS):]; li = c.findall("./*/" + RDF + "li"); d = c.find(RDF + "Description")
        if li:
            out[k] = [(x.text or "").strip() if len(x) == 0 else x for x in li]
        elif d is not None:
            out[k] = _node(d, {})
        elif any(a.startswith(CRS) for a in c.attrib) or len(c):      # rdf:parseType="Resource" and attribute-only forms
            out[k] = _node(c, {})
        else:
            out[k] = (c.text or "").strip()
    return out


def read_xmp(b):
    if re.search(rb"<!(DOCTYPE|ENTITY)", b, re.I) or b"\0<\0!" in b:
        raise ValueError("지원하지 않는 XML입니다")
    try:
        root = ET.fromstring(b.lstrip(b"\xef\xbb\xbf \r\n\t"))
    except ET.ParseError as e:
        raise ValueError("XMP 파일이 손상되었습니다 (%s)" % e)
    raw = {}
    for d in root.iter(RDF + "RDF"):
        for e in d.findall(RDF + "Description"):
            _node(e, raw)
    if not raw:
        raise ValueError("라이트룸 현상값이 없는 XMP입니다")
    return raw


_TOK = re.compile(r'\s*(?:--[^\n]*\n\s*)*("(?:\\.|[^"\\])*"|[A-Za-z_]\w*|[-+]?[\d.]+(?:[eE][-+]?\d+)?|[{}=,;\[\]])', re.S)


def read_lrtemplate(b):
    s = b.decode("utf-8-sig", "replace"); pos = 0; tok = []
    while True:
        m = _TOK.match(s, pos)
        if not m:
            break
        tok.append(m[1]); pos = m.end()
    if s[pos:].strip() or "{" not in tok:
        raise ValueError("lrtemplate 파일을 읽을 수 없습니다")
    i = tok.index("{")

    def val(i, depth=0):
        if depth > 40:
            raise ValueError("lrtemplate 구조가 너무 깊습니다")
        t = tok[i]
        if t != "{":
            return (re.sub(r"\\(.)", r"\1", t[1:-1], flags=re.S) if t[0] == '"' else t), i + 1
        i += 1; d, l = {}, []
        while tok[i] != "}":
            if tok[i] in ",;":
                i += 1
            elif tok[i] == "[":
                k = tok[i + 1].strip('"'); v, i = val(i + 4, depth + 1); d[k] = v
            elif tok[i + 1] == "=":
                k = tok[i]; v, i = val(i + 2, depth + 1); d[k] = v
            else:
                v, i = val(i, depth + 1); l.append(v)
        return (d if d or not l else l), i + 1
    try:
        t = val(i)[0]
    except IndexError:
        raise ValueError("lrtemplate 파일이 중간에 끊겼습니다")
    raw = dict(t.get("value", {}).get("settings", {}) if isinstance(t.get("value"), dict) else {})
    if not raw:
        raise ValueError("현상값이 없는 lrtemplate입니다")
    raw.setdefault("Name", t.get("title") or t.get("internalName") or ""); return raw


# ------------------------------------------------------------------------------------------------ tables
def decode_table(text):
    q = np.array([_A85[c] for c in text if c in _A85], np.int64); n = len(q); q = np.concatenate([q, np.zeros(-n % 5, np.int64)]).reshape(-1, 5)
    b = (q @ (85 ** np.arange(5)) & 0xFFFFFFFF).astype("<u4").tobytes()[:n // 5 * 4 + max(0, n % 5 - 1)]
    if len(b) < 5:
        raise ValueError("표가 비어 있습니다")
    size = struct.unpack_from("<I", b)[0]
    if size > 8 << 20:
        raise ValueError("표가 너무 큽니다")
    d = zlib.decompressobj().decompress(b[4:], size + 1)
    if len(d) != size:
        raise ValueError("표 길이가 맞지 않습니다")
    return d


def look_table(d):
    """dng look table: (array [val][hue][sat][3] = hue shift deg, sat scale, val scale;  srgb-encoded value axis?)"""
    kind, ver, h, s, v = struct.unpack_from("<5I", d)
    if kind != 0 or not (1 <= h <= 360 and 2 <= s <= 256 and 1 <= v <= 256) or len(d) < 20 + 12 * h * s * v + 4:
        raise ValueError("모르는 표 형식입니다")
    a = np.frombuffer(d, "<f4", 3 * h * s * v, 20).astype(float).reshape(v, h, s, 3)
    if not np.isfinite(a).all() or np.abs(a[..., 0]).max() > 360 or a[..., 1:].min() < 0 or a[..., 1:].max() > 64:
        raise ValueError("표 값이 잘못되었습니다")
    return a, struct.unpack_from("<I", d, 20 + 12 * h * s * v)[0] == 1


# ------------------------------------------------------------------------------------------------ meaning
def _f(raw, k, d=0.0):
    try:
        v = float(str(raw.get(k, d)).strip().lstrip("+")); return v if np.isfinite(v) else d
    except ValueError:
        return d


def _curve(raw, k):
    c = raw.get(k)
    if not isinstance(c, list):
        return None
    try:
        q = [float(t) for x in c if isinstance(x, str) for t in x.split(",")]
    except ValueError:
        return None
    p = sorted({x: y for x, y in zip(q[::2], q[1::2]) if 0 <= x <= 255 and 0 <= y <= 255}.items())
    return p if len(p) >= 2 and any(abs(x - y) > 0.5 for x, y in p) else None


def parse(b, stem=""):
    """bytes -> dict(name, values..., advice=[...], omitted=[...], warn=[...])"""
    if len(b) > MAX_BYTES:
        raise ValueError("파일이 너무 큽니다")
    raw = read_lrtemplate(b) if re.match(rb"\s*(\xef\xbb\xbf)?s\s*=\s*\{", b) else read_xmp(b)
    if not any(k in raw for k in ("ProcessVersion", "Version", "Exposure2012", "Exposure", "ToneCurvePV2012", "CameraProfile", "Look", "HueAdjustmentRed")):
        raise ValueError("마스크(부분 보정)만 든 프리셋이라 옮길 색이 없습니다" if any("Correction" in k for k in raw) else "라이트룸 현상값이 없는 파일입니다")
    f = lambda k, d=0.0: _f(raw, k, d); clip = lambda v, a=100: max(-a, min(a, v)); p = {}; adv, om, warn = [], [], []
    nm = raw.get("Name"); nm = next((x for x in nm if isinstance(x, str) and x), "") if isinstance(nm, list) else nm if isinstance(nm, str) else ""
    p["name"] = nm.strip() or stem
    new = any("2012" in k for k in raw) or f("ProcessVersion") >= 6.7
    par = [f("Parametric" + k) for k in ("Shadows", "Darks", "Lights", "Highlights")]
    if new:
        ev = f("Exposure2012"); p["tone"] = [clip(f(k + "2012")) for k in ("Contrast", "Highlights", "Shadows", "Whites", "Blacks")]; cv = "ToneCurvePV2012"; cl = "Clarity2012"
    else:                                                               # PV2003 / 2010: intent only, Adobe's own conversion is not published
        br = (f("Brightness", 50) - 50) / 50; ev = f("Exposure") + 0.25 * br; par[1] += 30 * br; par[2] += 30 * br
        p["tone"] = [clip(f("Contrast", 25) - 25), clip(-f("HighlightRecovery")), clip(f("FillLight")), 0.0, clip(-2 * (f("Shadows", 5) - 5))]; cv, cl = "ToneCurve", "Clarity"
        warn.append("예전 방식(2010년 이전) 프리셋이라 톤을 비슷하게만 옮김")
    p["ev"] = clip(ev, 5); p["param"] = [clip(v) for v in par]; sp = [f("Parametric" + k + "Split", d) for k, d in (("Shadow", 25), ("Midtone", 50), ("Highlight", 75))]
    p["splits"] = sp if 0 < sp[0] < sp[1] < sp[2] < 100 else [25.0, 50.0, 75.0]
    p["curves"] = [_curve(raw, cv + c) for c in ("", "Red", "Green", "Blue")]
    p["sat"], p["vib"] = clip(f("Saturation")), clip(f("Vibrance"))
    p["hsl"] = [[clip(f(k + b)) for b in BANDS] for k in ("HueAdjustment", "SaturationAdjustment", "LuminanceAdjustment")]; p["gray"] = [clip(f("GrayMixer" + b)) for b in BANDS]
    z = lambda n, old: (f("ColorGrade%sHue" % n, f("SplitToning%sHue" % n)) % 360, clip(f("ColorGrade%sSat" % n, f("SplitToning%sSaturation" % n) if old else 0)), clip(f("ColorGrade%sLum" % n)))
    p["grade"] = [z("Shadow", 1), z("Midtone", 0), z("Highlight", 1), z("Global", 0)]; p["blend"], p["balance"] = max(0, clip(f("ColorGradeBlending", 50))), clip(f("SplitToningBalance"))
    p["cal"] = [clip(f(k)) for k in ("ShadowTint", "RedHue", "RedSaturation", "GreenHue", "GreenSaturation", "BlueHue", "BlueSaturation")]
    p["wb"] = [clip(f("IncrementalTemperature")), clip(f("IncrementalTint"))]
    # profile
    look = raw.get("Look") if isinstance(raw.get("Look"), dict) else {}; ln = look.get("Name", ""); ln = ln if isinstance(ln, str) else ""; cp = raw.get("CameraProfile", ""); cp = cp if isinstance(cp, str) else ""
    p["mono"] = str(raw.get("ConvertToGrayscale", "")).lower() == "true" or "monochrome" in (ln + cp).lower() or ln.startswith("B&W")
    p["look"] = None; tid = raw.get("LookTable"); src = raw; amt = 1.0
    if not tid and isinstance(look.get("Parameters"), dict) and look["Parameters"].get("LookTable"):
        src = look["Parameters"]; tid = src["LookTable"]; amt = max(0, min(2, _f(look, "Amount", 1.0)))
    if tid:
        t = src.get("Table_%s" % tid) or raw.get("Table_%s" % tid)
        try:
            if not isinstance(t, str):
                raise ValueError("표가 파일에 없음")
            p["look"] = look_table(decode_table(t)) + (amt,)
        except (ValueError, zlib.error, struct.error) as e:
            warn.append("프로필 색상표를 반영하지 못함 (%s)" % e)
    if any(k == "RGBTable" for q in (raw, look, look.get("Parameters") if isinstance(look.get("Parameters"), dict) else {}) for k in q):
        warn.append("프로필의 3D 색상표(RGBTable)는 아직 반영하지 못함: 색감이 많이 다를 수 있음")
    std = ("", "adobe ", "embedded", "default color", "camera ")
    if ln and not ln.lower().startswith("adobe ") and not p["look"]:
        warn.append("별도 프로필 '%s'이(가) 필요한 프리셋: 그 프로필의 색은 빠짐" % ln)
    elif cp and not cp.lower().startswith(std[1:]):
        warn.append("카메라 프로필 '%s'의 색은 빠짐" % cp)
    # what the camera must be told by hand / what is lost
    if abs(p["ev"]) > 0.5:
        adv.append("노출 보정 %+.1f EV" % (p["ev"] - np.sign(p["ev"]) * 0.5))
    if "Temperature" in raw and str(raw.get("WhiteBalance", "Custom")) not in ("As Shot", "Auto") and 2000 <= f("Temperature") <= 50000:
        adv.append("화이트밸런스 약 %dK%s" % (round(f("Temperature") / 100) * 100, ", 틴트 %+d" % f("Tint") if f("Tint") else ""))
    g = f("GrainAmount")
    if g > 0:
        adv.append("그레인 강도 %d, 크기 %s" % (max(1, min(6, round(g / 100 * 6 + 0.3))), "소" if f("GrainSize", 25) < 34 else "중" if f("GrainSize", 25) < 67 else "대"))
    for k, n in ((cl, "명료도"), ("Texture", "텍스처"), ("Dehaze", "디헤이즈"), ("PostCropVignetteAmount", "비네팅")):
        if f(k):
            om.append("%s %+d" % (n, f(k)))
    if any(raw.get(k) for k in ("MaskGroupBasedCorrections", "GradientBasedCorrections", "CircularGradientBasedCorrections", "PaintBasedCorrections", "RetouchAreas")):
        om.append("마스크/부분 보정")
    if isinstance(raw.get("PointColors"), list) and any(isinstance(x, str) and not x.startswith("-1") for x in raw["PointColors"]):
        om.append("포인트 컬러")
    p.update(advice=adv, omitted=om, warn=warn); return p
