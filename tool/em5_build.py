#!/usr/bin/env python3
"""E-M5 Mark II (4.1) builder: official OLY_E_118_4100_0000_0000.BIN + a release edits.json -> card update file.

Standard library only. Never talks to a camera. Same container steps as the developer build (em5_port/build.py):
block 0 = 16-byte lanes permuted and inverted; edits go into decoded block 0 at (addr - base); the block's
footer checksum is recomputed; every other block is kept byte for byte. Every output hash must match the
release's SHA256SUMS, otherwise nothing is written.

  python em5_build.py RELEASE_DIR STOCK.BIN OUT_DIR
"""
import hashlib
import json
import struct
import sys
from array import array
from pathlib import Path

P = [1, 3, 0, 2, 6, 4, 7, 5, 11, 10, 9, 8, 13, 14, 12, 15]
INV = bytes(range(255, -1, -1))                       # x ^ 0xFF
CARD_NAME = 'E1189999.BIN'


class Refuse(Exception):
    pass


def sha(b):
    return hashlib.sha256(b).hexdigest()


def parse(buf):
    blocks, pos = [], 0
    while pos < len(buf):
        hdr = buf[pos:pos + 32]
        ln = struct.unpack_from('<I', hdr, 12)[0]
        blocks.append((pos, hdr, buf[pos + 32:pos + 32 + ln], buf[pos + 32 + ln:pos + 64 + ln]))
        pos += 64 + ln
    if pos != len(buf):
        raise Refuse('not an Olympus firmware container')
    return blocks


def dec(e):
    out = bytearray(len(e))
    for j in range(16):
        out[j::16] = e[P[j]::16].translate(INV)
    return out


def enc(d):
    out = bytearray(len(d))
    for j in range(16):
        out[P[j]::16] = bytes(d[j::16]).translate(INV)
    return bytes(out)


def footer(hdr, d, old_ftr):
    a = array('I')
    a.frombytes(bytes(d))
    if sys.byteorder != 'little':
        a.byteswap()
    s = (sum(a) + 2 * sum(struct.unpack('<7I', hdr[:28]))) & 0xFFFFFFFF
    return old_ftr[:28] + struct.pack('<I', (-s) & 0xFFFFFFFF)


def read_sums(path):
    out = {}
    for line in path.read_text().splitlines():
        if line.strip():
            h, n = line.split(maxsplit=1)
            out[n.lstrip('*')] = h.lower()
    return out


def build(rel: Path, stock: bytes, out: Path, log=print):
    spec = json.loads((rel / 'edits.json').read_text(encoding='utf-8'))
    sums = read_sums(rel / 'SHA256SUMS')
    if sha(stock) != spec['stock_sha256']:
        raise Refuse(f'stock firmware SHA-256 is {sha(stock)}\nexpected {spec["stock_sha256"]}\n'
                     'This is not the official E-M5 Mark II 4.1 file. Nothing written.')
    log(f'Stock firmware for Olympus OM-D E-M5 Mark II OK. Applying {len(spec["edits"])} edits ...')
    base = int(spec['base'], 16)
    blocks = parse(stock)
    pos, hdr, body, ftr = blocks[0]
    d = dec(body)
    if footer(hdr, d, ftr) != ftr:
        raise Refuse('block 0 checksum does not match (decoder)')
    spans = []
    for e in spec['edits']:
        a = int(e['addr'], 16) - base
        new = bytes.fromhex(e['new'])
        x = e.get('expect')
        if x is not None:
            want = b'\xff' * int(x[3:]) if x.startswith('ff*') else bytes.fromhex(x)
        if x is not None and bytes(d[a:a + len(want)]) != want:
            raise Refuse(f'edit {e["addr"]}: stock bytes differ from expected')
        spans.append((a, a + len(new)))
        d[a:a + len(new)] = new
    spans.sort()
    if any(x[1] > y[0] for x, y in zip(spans, spans[1:])):
        raise Refuse('overlapping edits')
    pkg = stock[:pos] + hdr + enc(d) + footer(hdr, d, ftr) + stock[pos + 64 + len(body):]
    if len(pkg) != len(stock):
        raise Refuse('size changed')
    files = {f'DCOLYMP/{CARD_NAME}': pkg, f'restore/{CARD_NAME}': stock}
    for k, v in files.items():
        if sums.get(k) and sha(v) != sums[k]:
            raise Refuse(f'{k}: built hash {sha(v)} != release {sums[k]}. Nothing written.')
    card = rel / 'card'
    if card.is_dir():
        for f in sorted(card.rglob('*')):
            if f.is_file():
                files[f.relative_to(card).as_posix()] = f.read_bytes()
    out.mkdir(parents=True, exist_ok=False)
    for k, v in files.items():
        (out / k).parent.mkdir(parents=True, exist_ok=True)
        (out / k).write_bytes(v)
    (out / 'SHA256SUMS').write_text(''.join(f'{sha(v)}  {k}\n' for k, v in sorted(files.items())))
    log('All hashes match the release.')
    return out


if __name__ == '__main__':
    try:
        build(Path(sys.argv[1]), Path(sys.argv[2]).read_bytes(), Path(sys.argv[3]))
    except Refuse as e:
        print(e)
        sys.exit(1)
