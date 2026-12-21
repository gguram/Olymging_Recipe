"""np3.py - Nikon Flexible Color Picture Control (.NP3 "0310") parser.

Format knowledge adapted (with attribution, all MIT) from
  * ssssota/nikon-flexible-color-picture-control  (TypeScript reader/writer)
  * open-camera-color-studio calibrator/np3_format.py
  * np3-lab crates/np3-core/src/np3.rs, tone_curve.rs (field names mirrored)

File = 'NCP\\0' followed by a stream of TLV records, tag/len big endian:
    [u32 tag][u32 len][len bytes]
  tag = (record_id << 8): id 1 version "0310", 2 name (20 B), 3..0x1e two-byte
  records [value, aux], 0x1f colour blender (28 B), 0x20 colour grading (20 B).
  After those, "chunks" with the same shape but odd tags:
    tag 0x00010100 : UTF-8 comment (len even, NUL padded)
    tag 0x00000002 : tone curve (len 578)
    tag 0x00000000 : terminator (no length word)
Decoded value conventions (v = stored byte):
  sharpening / clarity / mid-range : (v-128)/4        (0xFF = Auto -> None)
  contrast, highlights, shadows, white, black, saturation : v-128
      (0x01 sentinel = replaced by a tone curve -> None)
  blender: 8 x (hue, chroma, brightness) = v-128   (red..magenta)
  grading: 3 x 4 B [0x80|hue>>8, hue&255, chroma+128, brightness+128],
           flags 01 01 01 00, then blending(+128), 01, balance(+128), 01
  tone curve payload (578 B): 'I0'+6 hdr bytes(8) count(1) 20x(x,y) pad(15) 257xu16BE(0..32767)
Only 0310 is decoded fully.  0300/0210/0100 are walked generically and the
few record ids that coincide (name, sharpening, saturation ...) are filled if
present; `supported` is False for them.
Run `python -I np3.py --selftest` to validate against both reference repos
and the local corpus.
"""
from __future__ import annotations
import struct, sys, os, glob, json
from dataclasses import dataclass, field
from typing import Optional, List, Dict, Tuple

MAGIC = b"NCP\x00"
BLENDER_NAMES = ("red", "orange", "yellow", "green", "cyan", "blue", "purple", "magenta")
# record id -> field (0310)
ID_FIELDS = {6: "sharpening", 7: "clarity", 0x16: "mid_range_sharpening",
             0x19: "contrast", 0x1a: "highlights", 0x1b: "shadows",
             0x1c: "white_level", 0x1d: "black_level", 0x1e: "saturation"}
TAG_COMMENT, TAG_CURVE, TAG_END = 0x00010100, 0x00000002, 0


@dataclass
class Record:
    tag: int
    data: bytes
    @property
    def rid(self) -> int:
        return self.tag >> 8 if self.tag & 0xFF == 0 and self.tag < 0x10000 else -1


@dataclass
class ToneCurve:
    points: List[Tuple[int, int]]      # up to 20 (x,y) 0..255 control points
    raw: List[int]                     # 257 x 0..32767 table (what the camera uses)


@dataclass
class NP3:
    version: str = "0310"
    supported: bool = True
    name: str = ""
    comment: Optional[str] = None
    sharpening: Optional[float] = None
    clarity: Optional[float] = None
    mid_range_sharpening: Optional[float] = None
    contrast: Optional[int] = None
    highlights: Optional[int] = None
    shadows: Optional[int] = None
    white_level: Optional[int] = None
    black_level: Optional[int] = None
    saturation: int = 0
    # name -> (hue, chroma, brightness) each -100..100
    color_blender: Dict[str, Tuple[int, int, int]] = field(
        default_factory=lambda: {n: (0, 0, 0) for n in BLENDER_NAMES})
    # zone -> (hue 0..359 deg, chroma, brightness)
    grading: Dict[str, Tuple[int, int, int]] = field(
        default_factory=lambda: {z: (0, 0, 0) for z in ("highlights", "midtone", "shadows")})
    blending: int = 50
    balance: int = 0
    tone_curve: Optional[ToneCurve] = None
    records: List[Record] = field(default_factory=list)   # raw TLV for round trip
    unknown_ids: Dict[int, bytes] = field(default_factory=dict)

    @property
    def has_curve(self):
        return self.tone_curve is not None


def _q(v):  # quarter-step slider, 0xFF = Auto
    return None if v == 0xFF else (v - 128) / 4.0


NCP_LEN = 638


def is_ncp0100(buf: bytes) -> bool:
    """NP2-era Picture Control (PICCONnn.NCP, '0100', fixed 638 B) - layout per np3-lab ncp.rs (MIT)."""
    return len(buf) == NCP_LEN and buf[:4] == MAGIC and buf[4:12] == b"\0\0\0\x01\0\0\0\x24" and buf[12:16] == b"0100"


def parse_ncp(buf: bytes) -> NP3:
    """Same mapping as np3_engine/np3_parse.c parse_ncp (bit-exact contract):
    contrast/saturation step*33, brightness step*30 -> highlights & shadows, hue step*12 -> all blender hues,
    mono -> saturation -100, contrast byte 0x01 -> custom 257 tone table at 0x78. Sharpening, mono filter/toning unmapped."""
    def step(v, lo, hi):
        return 0 if v in (0xFF, 0x01) else max(lo, min(hi, v - 0x80))
    n = NP3(version="0100", supported=True)
    n.name = buf[0x10:0x24].split(b"\0")[0].decode("ascii", "replace").strip()
    mono = buf[0x24] == 0x06 and buf[0x25] == 0x4D
    if buf[0x29] == 0x01:
        cnt = min(buf[0x40], 20)
        pts = [(buf[0x41 + 2 * i], buf[0x42 + 2 * i]) for i in range(cnt)]
        raw = [min(v, 32767) for v in struct.unpack_from(">257H", buf, 0x78)]
        n.tone_curve = ToneCurve(pts, raw)
    else:
        n.contrast = step(buf[0x29], -3, 3) * 33
        n.highlights = n.shadows = step(buf[0x2A], -1, 1) * 30
    if mono:
        n.saturation = -100
    else:
        n.saturation = step(buf[0x2B], -3, 3) * 33
        h = step(buf[0x2C], -3, 3) * 12
        n.color_blender = {nm: (h, 0, 0) for nm in BLENDER_NAMES}
    return n


def parse(buf: bytes) -> NP3:
    if len(buf) < 12 or buf[:4] != MAGIC:
        raise ValueError("not an NCP/NP3 file (bad magic)")
    if is_ncp0100(buf):
        return parse_ncp(buf)
    recs: List[Record] = []
    pos = 4
    while pos + 4 <= len(buf):
        tag = struct.unpack_from(">I", buf, pos)[0]
        if tag == TAG_END:
            pos += 4
            break
        if pos + 8 > len(buf):
            raise ValueError("truncated record header at %d" % pos)
        ln = struct.unpack_from(">I", buf, pos + 4)[0]
        if pos + 8 + ln > len(buf):
            raise ValueError("record tag %#x len %d overruns file" % (tag, ln))
        recs.append(Record(tag, bytes(buf[pos + 8:pos + 8 + ln])))
        pos += 8 + ln
    n = NP3(records=recs)
    if pos != len(buf):
        raise ValueError("%d trailing bytes after terminator" % (len(buf) - pos))
    by = {r.rid: r.data for r in recs if r.rid > 0}
    n.version = by.get(1, b"????").decode("ascii", "replace")
    n.supported = n.version == "0310"
    n.name = by.get(2, b"").split(b"\0")[0].decode("ascii", "replace").strip()
    for r in recs:
        if r.tag == TAG_COMMENT:
            n.comment = r.data.rstrip(b"\0").decode("utf-8", "replace")
        elif r.tag == TAG_CURVE:
            d = r.data
            # bytes 2..7 of the "I0" UDC header vary between writers (editor
            # metadata); only the 'I0' prefix and the length are enforced.
            if len(d) != 578 or d[:2] != b"I0":
                raise ValueError("bad tone-curve chunk")
            cnt = d[8]
            if not 0 <= cnt <= 20:
                raise ValueError("bad curve point count %d" % cnt)
            pts = [(d[9 + 2 * i], d[10 + 2 * i]) for i in range(cnt)]
            raw = list(struct.unpack(">257H", d[64:578]))
            n.tone_curve = ToneCurve(pts, raw)
    for rid, data in by.items():
        f = ID_FIELDS.get(rid)
        if f and len(data) == 2 and n.supported:
            v = data[0]
            if f in ("sharpening", "clarity", "mid_range_sharpening"):
                setattr(n, f, _q(v))
            else:
                setattr(n, f, None if v == 1 and n.has_curve else v - 128)
        elif rid not in (1, 2, 0x1f, 0x20):
            n.unknown_ids[rid] = data
    if n.supported:
        b = by.get(0x1f)
        if b is None or len(b) != 28:
            raise ValueError("missing/short colour blender record")
        n.color_blender = {nm: tuple(x - 128 for x in b[3 * i:3 * i + 3])
                           for i, nm in enumerate(BLENDER_NAMES)}
        g = by.get(0x20)
        if g is None or len(g) != 20:
            raise ValueError("missing/short colour grading record")
        for i, z in enumerate(("highlights", "midtone", "shadows")):
            w = g[4 * i:4 * i + 4]
            n.grading[z] = ((((w[0] & 0x0F) << 8) + w[1]), w[2] - 128, w[3] - 128)
        n.blending, n.balance = g[16] - 128, g[18] - 128
    return n


def load(path: str) -> NP3:
    with open(path, "rb") as f:
        return parse(f.read())


def to_bytes(n: NP3) -> bytes:
    """Re-encode from the decoded fields onto the raw record skeleton.
    Used by the selftest: parse -> to_bytes must be byte-identical, which
    proves every decoded field uses the right offset/encoding."""
    out = bytearray(MAGIC)
    for r in n.records:
        d = bytearray(r.data)
        rid = r.rid
        if rid == 2:
            d[:] = n.name.encode("ascii").ljust(len(d), b"\0")
        elif n.supported and rid in ID_FIELDS and len(d) == 2:
            v = getattr(n, ID_FIELDS[rid])
            if v is None:
                pass
            elif ID_FIELDS[rid] in ("sharpening", "clarity", "mid_range_sharpening"):
                d[0] = int(round(v * 4)) + 128
            else:
                d[0] = v + 128
        elif rid == 0x1f:
            for i, nm in enumerate(BLENDER_NAMES):
                for j in range(3):
                    d[3 * i + j] = n.color_blender[nm][j] + 128
        elif rid == 0x20:
            for i, z in enumerate(("highlights", "midtone", "shadows")):
                h, c, b = n.grading[z]
                d[4 * i:4 * i + 4] = bytes([0x80 | (h >> 8), h & 255, c + 128, b + 128])
            d[16], d[18] = n.blending + 128, n.balance + 128
        elif r.tag == TAG_COMMENT:
            d[:] = (n.comment or "").encode("utf-8").ljust(len(d), b"\0")
        elif r.tag == TAG_CURVE and n.tone_curve:
            d[8] = len(n.tone_curve.points)
            for i, (x, y) in enumerate(n.tone_curve.points):
                d[9 + 2 * i], d[10 + 2 * i] = x, y
            d[64:578] = struct.pack(">257H", *n.tone_curve.raw)
        out += struct.pack(">II", r.tag, len(d)) + d
    out += b"\0\0\0\0"
    return bytes(out)


def describe(n: NP3) -> str:
    L = ["%s  v%s  name=%r  comment=%r" % ("NP3", n.version, n.name, (n.comment or "")[:40])]
    L.append("sharp=%s clarity=%s mid=%s sat=%s" % (n.sharpening, n.clarity, n.mid_range_sharpening, n.saturation))
    L.append("tone: " + ("curve %d pts" % len(n.tone_curve.points) if n.tone_curve else
             "contrast=%s hi=%s sh=%s white=%s black=%s" % (n.contrast, n.highlights, n.shadows, n.white_level, n.black_level)))
    L.append("blender(H,C,B): " + " ".join("%s=%s" % (k[:3], v) for k, v in n.color_blender.items()))
    L.append("grading(h,c,b): " + " ".join("%s=%s" % (k[:3], v) for k, v in n.grading.items())
             + " blending=%d balance=%d" % (n.blending, n.balance))
    return "\n".join(L)


# --------------------------------------------------------------------------
# selftest
# --------------------------------------------------------------------------
SSSSOTA = "samples"  # developer self-test only
OCCS = "presets"  # developer self-test only
CORPUS = "corpus"  # developer self-test only
# expected values transcribed from ssssota test/samples.test.ts
_LONG = "0123456789" * 25 + "012345"
SSS_EXPECT = {
    "vanilla": None, "comment-a": "a", "comment-ab": "ab", "comment-abcde": "abcde",
    "comment-hello-in-jp": "こんにちは", "longest-comment": _LONG,
    "tonecurve-noop": None, "comment-a-tonecurve": "a", "tonecurve-black": None,
    "tonecurve-white": None, "tonecurve-max-point": None, "longest-comment-jp": None,
    "longest-comment-emj": None}
SSS_POINTS = {"tonecurve-noop": [(0, 0), (128, 128), (255, 255)],
              "comment-a-tonecurve": [(0, 0), (128, 128), (255, 255)],
              "tonecurve-black": [(0, 0), (253, 0), (255, 255)],
              "tonecurve-white": [(0, 0), (2, 255), (255, 255)]}


def selftest(verbose=True) -> int:
    bad = 0
    def chk(cond, msg):
        nonlocal bad
        if not cond:
            bad += 1
            print("FAIL:", msg)
    for p in sorted(glob.glob(SSSSOTA + "/*.NP3")):
        stem = os.path.basename(p)[:-4]
        raw = open(p, "rb").read()
        n = parse(raw)
        chk(n.name == stem, "%s name %r" % (stem, n.name))
        chk((n.sharpening, n.mid_range_sharpening, n.clarity) == (2.0, 1.0, 0.5), stem + " sharp/mid/clarity")
        chk((n.saturation, n.blending, n.balance) == (0, 50, 0), stem + " sat/blend/balance")
        chk(all(v == (0, 0, 0) for v in n.color_blender.values()), stem + " blender")
        chk(all(v == (0, 0, 0) for v in n.grading.values()), stem + " grading")
        if stem in SSS_EXPECT and SSS_EXPECT[stem] is not None:
            chk(n.comment == SSS_EXPECT[stem], stem + " comment %r" % n.comment)
        if "tonecurve" in stem:
            chk(n.has_curve and n.contrast is None, stem + " curve flag")
            chk(len(n.tone_curve.raw) == 257 and n.tone_curve.raw[0] == 0 and n.tone_curve.raw[256] == 32767, stem + " raw ends")
            if stem in SSS_POINTS:
                chk(n.tone_curve.points == SSS_POINTS[stem], stem + " points")
            if stem == "tonecurve-noop":
                chk(n.tone_curve.raw == [round(i * 32767 / 256) for i in range(257)], stem + " linear table")
            if stem == "tonecurve-black":
                chk(n.tone_curve.raw[-3:] == [127, 16399, 32767] and not any(n.tone_curve.raw[:254]), stem + " black table")
            if stem == "tonecurve-white":
                chk(n.tone_curve.raw[:3] == [0, 16368, 32640] and set(n.tone_curve.raw[3:]) == {32767}, stem + " white table")
            if stem == "tonecurve-max-point":
                chk(len(n.tone_curve.points) == 20 and n.tone_curve.raw[1] == 164 and n.tone_curve.raw[128] == 15999, stem + " max-point")
        else:
            chk((n.contrast, n.highlights, n.shadows, n.white_level, n.black_level) == (0,) * 5, stem + " sliders")
        chk(to_bytes(n) == raw, stem + " byte-exact round trip")
    n_ok = n_all = 0
    fails = []
    versions: Dict[str, int] = {}
    nonmono = []
    files = sorted(glob.glob(OCCS + "/**/*.NP3", recursive=True)) + \
        sorted(glob.glob(CORPUS + "/**/*.NP3", recursive=True) + glob.glob(CORPUS + "/**/*.NCP", recursive=True))
    for p in files:
        n_all += 1
        try:
            raw = open(p, "rb").read()
            n = parse(raw)
            versions[n.version] = versions.get(n.version, 0) + 1
            if n.supported:
                assert to_bytes(n) == raw, "round-trip mismatch"
                if n.tone_curve and any(a > b for a, b in zip(n.tone_curve.raw, n.tone_curve.raw[1:])):
                    nonmono.append(os.path.basename(p))   # legal in the wild; renderer must not assume monotone
                assert all(-100 <= x <= 100 for v in n.color_blender.values() for x in v), "blender range"
            n_ok += 1
        except Exception as e:  # noqa
            fails.append((p, repr(e)))
    print("corpus files: %d parsed ok: %d  versions: %s" % (n_all, n_ok, versions))
    print("curves with non-monotone 257 table (kept as-is): %d" % len(nonmono))
    for p, e in fails:
        print("  PARSE FAILURE:", p, e)
    print("selftest %s (%d assertion failures)" % ("OK" if not bad else "FAILED", bad))
    return bad + len(fails)


if __name__ == "__main__":
    if "--selftest" in sys.argv:
        sys.exit(1 if selftest() else 0)
    for a in sys.argv[1:]:
        print(describe(load(a)))
