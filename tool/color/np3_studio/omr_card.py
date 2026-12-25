"""hv5: one file a recipe. An OMR file with, after its 512-byte record and its original, the parts the camera reads for more than Light:
HVR1 the Heavy colour table, FXR1 the Super Heavy effects, XMPZ the Lightroom settings put beside a RAW (SHARED.md; hv5: XMPS, not packed).
Cameras and builds that do not know them read the first 512 bytes only, of files up to 64 KB."""
import struct
import numpy as np
PARTS, OLD_MAX = (b"HVP1", b"HVR1", b"FXR1", b"XMPZ", b"XMPS"), 0x10000


def parts(b, at=512):
    while at + 8 <= len(b):
        n = struct.unpack_from("<I", b, at + 4)[0]
        if at + 8 + n > len(b):
            return
        yield b[at:at + 4], b[at + 8:at + 8 + n]; at += 8 + n


def bits(d):
    """rows of signed values -> the packed bits (np3x/heavy.inc rb_row)"""
    d = np.asarray(d, np.int64); z = np.where(d < 0, -2 * d - 1, 2 * d); assert z.max() < 1 << 17; o = []
    for row in z:
        q = row[None] >> np.arange(16)[:, None]; k = int(np.where(q < 20, q + 1 + np.arange(16)[:, None], 37).sum(1).argmin()); o.append(format(k, "04b"))
        for v in row.tolist():
            q = v >> k; o.append("1" * q + "0" + (format(v & (1 << k) - 1, "0%db" % k) if k else "") if q < 20 else "1" * 20 + format(v, "017b"))
    s = "".join(o); s += "0" * (-len(s) % 8); return int(s, 2).to_bytes(len(s) // 8, "big")


def pack_fxt(t):
    w = np.frombuffer(t[16:], "<u2").astype(np.int64); d = (np.diff(w, prepend=0) + 32768) % 65536 - 32768; return t[:16] + bits(d.reshape(-1, 36))


def pack_text(b):
    """np3x/xmp.inc xm_unpack: a byte c < 128: c + 1 bytes as they are; else c - 125 (3 .. 130) again from u16 back"""
    n = len(b); seen = {}; far = [(0, 0)] * n; cost = [0.] * (n + 1); take = [0] * n
    for i in range(n - 2):
        k = b[i:i + 3]; best = (0, 0)
        for j in reversed(seen.get(k, ())):
            l = 3
            while l < 130 and i + l < n and b[j + l] == b[i + l]:
                l += 1
            if l > best[0]:
                best = l, i - j
                if l == 130:
                    break
        seen.setdefault(k, []).append(i); far[i] = best
    for i in range(n - 1, -1, -1):
        cost[i] = cost[i + 1] + 1 + (.5 if not i or far[i - 1][0] else 0)
        for l in range(3, far[i][0] + 1):
            if cost[i + l] + 3 < cost[i]:
                cost[i] = cost[i + l] + 3; take[i] = l
    o = bytearray(struct.pack("<I", n)); i = p = 0
    while i <= n:
        if i == n or take[i]:
            while p < i:
                q = min(i, p + 128); o.append(q - p - 1); o += b[p:q]; p = q
        if i == n:
            break
        if take[i]:
            o.append(take[i] + 125); o += struct.pack("<H", far[i][1]); i += take[i]; p = i
        else:
            i += 1
    return bytes(o)


def text(d):
    """pack_text back"""
    o = bytearray(); i = 4
    while i < len(d):
        c = d[i]; i += 1
        if c < 128:
            o += d[i:i + c + 1]; i += c + 1
        else:
            k = d[i] | d[i + 1] << 8; i += 2
            for _ in range(c - 125):
                o.append(o[-k])
    assert len(o) == struct.unpack_from("<I", d)[0]; return bytes(o)


def join(omr, hvp=None, fxt=None, xmp=None):
    """the OMR file with these parts instead of the ones it has"""
    b = omr[:512] + b"".join(k + struct.pack("<I", len(d)) + d for k, d in parts(omr) if k not in PARTS)
    for k, d in ((b"HVP1", hvp), (b"FXR1", fxt and pack_fxt(fxt)), (b"XMPZ", xmp and pack_text(xmp))):
        if d:
            b += k + struct.pack("<I", len(d)) + d
    return b


def looks(xmps):
    """{tag: settings} of the camera's own recipes -> EM1MOD/LOOKS.LRX"""
    return b"".join(struct.pack("<II", t, len(x)) + x for t, x in sorted(xmps.items()))


def complete(omr):
    """an OMR file with everything the camera can use of its original. (bytes, note)"""
    import hvp, fx, lr_preset as LP, lr_sidecar, omr as O
    omr = join(omr); r = O.unpack(omr); (t, warn), f = hvp.program(omr), None
    if t:
        raw = r["lr"]; f = fx.pack(fx.settings((LP.read_lrtemplate(raw) if LP.re.match(rb"\s*(\xef\xbb\xbf)?s\s*=\s*\{", raw) else LP.read_xmp(raw)) if raw else {}), struct.unpack_from("<I", t, 4)[0])
    try:
        x, note = lr_sidecar.from_omr(omr)
    except (ValueError, AssertionError) as e:                                               # an old .lrtemplate, or too much for the camera's 16 KB
        x, note = None, "XMP: %s" % e
    b = join(omr, t, f, x)
    if len(b) > OLD_MAX:                                                                    # other cameras read OMR files up to 64 KB: they must go on doing so
        b = join(omr, t, f); note = "XMP left out: too large"
        if len(b) > OLD_MAX:
            b = join(omr, None, None, x); note = "Light only: too large"
    return b, "; ".join(n for n in (warn, note) if n)
