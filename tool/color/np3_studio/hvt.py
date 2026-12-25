"""HVT: the colour table of the camera's recipe mode "Heavy", made from an OMR file (its original preset inside).
File (SHARED.md): 'HVT1', u32 tag, u32 size 74084, u32 sum, name 16; 17 (Y) x 33 (Cb) x 33 (Cr) u32 nodes: Cr 8.2 << 22 | Y 8.4 << 10 | Cb 8.2.
tag = FNV-1a of the camera's 64-byte slot record, also the file name: EM1MOD/HEAVY/<tag>.HVT
python hvt.py FILE.OMR|DIR [...] -o DIR"""
import glob, os, struct, sys
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__))
if HERE not in sys.path:
    sys.path.insert(0, HERE)
import omr as O                                                           # noqa: E402
NY, NC, SIZE = 17, 33, 32 + 17 * 33 * 33 * 4
M = np.array([[.299, .587, .114], [-.168736, -.331264, .5], [.5, -.418688, -.081312]]); MI = np.linalg.inv(M)
OFF = np.array([0, 128, 128])


def to_ycc(x):
    return (np.asarray(x, float) @ M.T) * 255 + OFF


def to_rgb(y):
    return np.clip(((np.asarray(y, float) - OFF) / 255) @ MI.T, 0, 1)


def record(b):
    """the 64-byte slot record the camera makes from an OMR (np3x/xf_omr.c omr_parse)"""
    O.unpack(b); r = bytearray(64)
    if b[478] & 1:
        w = struct.unpack_from("<3h", b, 480); r[24] = b[478] & 9; r[25], r[26] = b[494], b[495]; struct.pack_into("<2h", r, 27, w[0], w[1])
    else:
        for k in range(12):
            r[k], r[33 + k], r[12 + k] = b[52 + 3 * k], b[53 + 3 * k], b[54 + 3 * k]
    r[31] = 2; r[46] = 3
    for k in range(15):
        c = b[12 + k]
        if not c:
            break
        r[48 + k] = c if 0x20 <= c < 0x7f and c != 0x40 else 0x5f
    return bytes(r)


def fnv(b):
    h = 0x811c9dc5
    for x in b:
        h = ((h ^ x) * 0x01000193) & 0xffffffff
    return h or 1


def target(b):
    """rgb -> rgb of the original in the OMR, or None when it has none"""
    r = O.unpack(b)
    if r["lr"]:
        p = O.LP.parse(r["lr"]); return lambda x: O.LM.render(p, x)
    return O.target_of(r["np3"], bool(r["bridge"])) if r["np3"] else None


def nodes(f):
    p = np.stack(np.meshgrid(np.arange(NY) * 16., np.arange(NC) * 8., np.arange(NC) * 8., indexing="ij"), -1).reshape(-1, 3)
    v = to_rgb(p); o = to_ycc(np.clip(np.concatenate([f(q) for q in np.array_split(v, 5)]), 0, 1)); i = lambda k, s, m: np.clip(np.rint(o[:, k] * s), 0, m).astype(np.uint32)
    return i(2, 4, 1020) << 22 | i(0, 16, 4080) << 10 | i(1, 4, 1020)


def pack(n, tag, name="", swap=False):
    """swap: a picture buffer with Cr before Cb"""
    n = np.asarray(n, np.uint32)
    if swap:
        n = n.reshape(NY, NC, NC).transpose(0, 2, 1).ravel(); n = (n & 1023) << 22 | n & 0x3ffc00 | n >> 22
    s = 0
    for v in n.tolist():
        s = ((s << 1 | s >> 31) + v) & 0xffffffff
    return struct.pack("<4sIII16s", b"HVT1", tag, SIZE, s, name.encode("ascii", "replace")[:15]) + n.astype("<u4").tobytes()


def from_omr(b, f=None):
    """(file name, bytes) or None"""
    f = f or target(b)
    if f is None:
        return None
    t = fnv(record(b)); return "%08X.HVT" % t, pack(nodes(f), t, O.unpack(b)["name"])


def main(a):
    out = a[a.index("-o") + 1] if "-o" in a else "HEAVY"; src = [x for i, x in enumerate(a) if x != "-o" and (not i or a[i - 1] != "-o")]; os.makedirs(out, exist_ok=True)
    for p in [q for s in src for q in (sorted(glob.glob(os.path.join(s, "*.OMR"))) if os.path.isdir(s) else [s])]:
        r = from_omr(open(p, "rb").read()); print(os.path.basename(p), r[0] if r else "원본이 없어 건너뜀")
        if r:
            open(os.path.join(out, r[0]), "wb").write(r[1])


if __name__ == "__main__":
    main(sys.argv[1:])
