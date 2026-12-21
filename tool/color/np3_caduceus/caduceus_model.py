"""caduceus_model.py - PC model of how the Caduceus E-M1 II look controls change colour.

Sources (read-only, caduceus-em1ii, Apache-2.0; constants copied with attribution):
  * 12-sector engine : webapp/src/preview.ts (CENTRE/WIDTH/GAIN_POS/GAIN_NEG, ANGLE_OFFSET 15, SAT_SCALE 1.5,
                       HUE_DEG_PER_STEP 5.5, sectorLut + the per-pixel loop).  Light LUT/hue LUT: the E-M1 II build's
                       own extended tables patches/omdem1mk2/sd_loader/hl_luts.inc (+-15 steps).
  * tone H/S/M       : tools/ep7_tone_model.py (E-P7 firmware routine, bit exact vs emulator).  ASSUMPTION: TruePic VIII
                       uses the same tone code (the E-M1 II colour stage is byte-identical to the E-P7's; tone is
                       "works, HL +-14 / SH +-24 at +-7" on camera, ARCH §7.3, but the LUT itself was never compared).
  * Blacks/Whites    : tools/ep7_tone.py remap() (E-P7 patches/tone_ends; NOT ported to the E-M1 II yet).
  * split tone       : webapp/src/split.ts bendSplit/SPLIT_K (OM-3 st_run; E-P7 port drafted, NOT on the E-M1 II).
  * matrix           : docs/LOOK_FORMAT_V4.md (3x3 in linear RGB, rows sum 1, 6 free off-diagonals, +-64/128).
  * RGB curves       : np3_to_quasi.py / db.firmware Quasi LUT model (257 knots, 12-bit); NOT in Caduceus.
Fidelity: the stock set is the repo's own preview model ("approximation of an approximation", camera-checked only for
Velvia by eye, v0.3b4).  hue degrees per step (5.5 vs 11) and the YCC sector angle offset are unverified.
"""
import importlib.util, os, sys
import numpy as np

sys.dont_write_bytecode = True
HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "caduceus")  # Caduceus tools (Apache-2.0)
sys.path.insert(0, os.path.join(HERE, "..", "np3"))
from colorlib import srgb_to_linear, linear_to_srgb, LUMA  # noqa: E402

# ---------------------------------------------------------------- firmware constants (preview.ts)
CENTRE = np.array([12197, 9466, 8192, 6736, 3095, 30401, 28945, 27489, 24212, 20753, 16111, 15019]) / 32768 * 360
WIDTH = np.array([3823, 5461, 3959, 2685, 5006, 9057, 6872, 2867, 4642, 6690, 8055, 5643]) / 32768 * 360
GAIN_POS = np.array([240, 240, 240, 256, 369, 328, 382, 382, 300, 615, 400, 656], float)
GAIN_NEG = np.array([385, 385, 395, 493, 513, 395, 385, 385, 395, 395, 395, 395], float)
ANGLE_OFFSET, SAT_SCALE = 15.0, 1.5
HUE_DEG_PER_STEP = -2.0   # camera-measured 2026-12-15 (RAW data edit, PRB_HUEP/HUEM/BYH on one ORF: best -2.0, was +5.5 from preview.ts)
SECTOR_NAMES = ("yellow", "orange", "orange-red", "red", "magenta", "violet", "blue", "blue-cyan", "cyan",
                "green-cyan", "green", "yellow-green")
# hl_luts.inc (E-M1 II build): index u+15, u = -15..15; native light units (/4096 -> Y offset at chroma >= 0.25)
L_LUT = np.array([-1000, -900, -800, -700, -600, -500, -400, -350, -300, -250, -200, -150, -100, -50, -25, 0,
                  25, 50, 100, 150, 200, 250, 300, 350, 400, 500, 600, 700, 800, 900, 1000], float)
HL_MAX = 15
SAT_MIN_NIB, SAT_MAX_NIB = -8, 7          # nibble field of the tone record (+38..43), look_fill clamps to +-10 after x strength
# OM-3 / E-P7 split tone st_k table (webapp/src/split.ts)
SPLIT_K = np.array([[7, 7, -57], [26, -4, -47], [37, -12, -33], [43, -18, -18], [39, -26, 29], [17, -19, 53],
                    [-11, -5, 56], [-33, 9, 39], [-43, 18, 18], [-45, 24, -5], [-36, 25, -36], [-13, 17, -55]], float)

# ---------------------------------------------------------------- tone model (import the repo's own code, read-only)
def _load(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    m = importlib.util.module_from_spec(spec)
    sys.modules[name] = m
    spec.loader.exec_module(m)
    return m


sys.path.insert(0, REPO + "/tools")
_ends = _load("ep7_tone", REPO + "/tools/ep7_tone.py")
_tm = _load("ep7_tone_model", REPO + "/tools/ep7_tone_model.py")
sys.path.pop(0)
BASE_LUT = np.array(_tm.base_lut(), float)
_lut_cache = {}


def tone_delta(h=0, m=0, s=0, b=0, w=0):
    """(256,) array: toned LUT minus the stock base LUT, in 0..1 display units (1023 = 1.0)."""
    key = (h, m, s, b, w)
    if key not in _lut_cache:
        _lut_cache[key] = (np.array(_tm.tone_lut(h, s, m, b, w), float) - BASE_LUT) / 1023.0
    return _lut_cache[key]


# ---------------------------------------------------------------- 12-sector engine
def sector_bins(hue, light, sat, wide=False, nb=720, native=False):
    """per-hue-bin (sat multiplier, hue shift rad, light offset) from 12 integer steps each."""
    hue, light, sat = (np.asarray(v, float) for v in (hue, light, sat))
    if native:                            # offline fitting: continuous steps, light in native units, no clamps
        sc = np.where(sat >= 0, sat * GAIN_POS, sat * GAIN_NEG) / 5 * SAT_SCALE
        nat = light
    elif wide:                              # hypothetical widened engine: no clamp, light LUT extrapolated at its end slope
        sc = np.where(sat >= 0, sat * GAIN_POS, sat * GAIN_NEG) / 5 * SAT_SCALE
        nat = np.where(np.abs(light) <= 15, np.interp(light, np.arange(-15, 16), L_LUT),
                       np.sign(light) * (1000 + (np.abs(light) - 15) * 100))
    else:
        sat = np.clip(sat, -10, 10)
        sc = np.where(sat >= 0, sat * GAIN_POS, sat * GAIN_NEG) / 5 * SAT_SCALE
        nat = L_LUT[np.clip(light, -HL_MAX, HL_MAX).astype(int) + HL_MAX]
        hue = np.clip(hue, -HL_MAX, HL_MAX)
    h = (np.arange(nb) + 0.5) * (360 / nb)
    c = (CENTRE + ANGLE_OFFSET) % 360
    d = (h[:, None] - c + 540) % 360 - 180
    x = np.clip(d / np.maximum(WIDTH, 1), -1, 1)
    w = np.maximum(0, np.cos(x * np.pi / 2))
    sw = w.sum(1, keepdims=True)
    w = np.where(sw > 1e-6, w / np.maximum(sw, 1e-6), 1 / 12)
    satm = np.clip(1 + (w @ sc) / 1000.0, 0, 3)
    shift = np.radians(w @ (hue * HUE_DEG_PER_STEP))
    lsum = (w @ nat) / 4096.0
    return satm, shift, lsum


def _ycc(rgb):
    r, g, b = rgb[..., 0], rgb[..., 1], rgb[..., 2]
    return (0.299 * r + 0.587 * g + 0.114 * b, -0.168736 * r - 0.331264 * g + 0.5 * b, 0.5 * r - 0.418688 * g - 0.081312 * b)


def apply_sectors(rgb, hue, light, sat, wide=False, native=False):
    if not (any(hue) or any(light) or any(sat)):
        return rgb
    y, cb, cr = _ycc(rgb)
    satm, shift, lsum = sector_bins(hue, light, sat, wide, native=native)
    nb = len(satm)
    hd = np.degrees(np.arctan2(cr, cb)) % 360
    b = np.minimum(nb - 1, (hd * (nb / 360)).astype(int))
    chroma = np.hypot(cb, cr)
    ang = np.radians(hd) + shift[b]
    ch = chroma * satm[b]
    y2 = y + lsum[b] * np.minimum(1, chroma / 0.25)
    cb2, cr2 = ch * np.cos(ang), ch * np.sin(ang)
    out = np.stack([y2 + 1.402 * cr2, y2 - 0.344136 * cb2 - 0.714136 * cr2, y2 + 1.772 * cb2], -1)
    return np.clip(out, 0, 1)


# ---------------------------------------------------------------- the other stages
def apply_luma_tone(rgb, delta):
    """luminance-only tone (preview.ts): Y += delta(Y), Cb/Cr untouched."""
    y, cb, cr = _ycc(rgb)
    y2 = y + np.interp(y * 255.0, np.arange(256), delta)
    return np.clip(np.stack([y2 + 1.402 * cr, y2 - 0.344136 * cb - 0.714136 * cr, y2 + 1.772 * cb], -1), 0, 1)


def apply_matrix(rgb, m6):
    """v4 matrix in linear light; m6 = (m01,m02,m10,m12,m20,m21) in 1/128, rows sum to 1."""
    m01, m02, m10, m12, m20, m21 = m6
    M = np.array([[128 - m01 - m02, m01, m02], [m10, 128 - m10 - m12, m12], [m20, m21, 128 - m20 - m21]], float) / 128
    return linear_to_srgb(np.clip(srgb_to_linear(rgb) @ M.T, 0, 1))


def split_luts(sh_c, sh, hl_c, hl):
    ks, kh = SPLIT_K[sh_c] * sh, SPLIT_K[hl_c] * hl
    luts = []
    for c in range(3):
        t = np.arange(256) * 4095 / 255
        r = 4095 - t
        ws, wh = t * r / 4096 * r / 4096, t * t / 4096 * r / 4096
        v = np.clip(t + (ks[c] * ws + kh[c] * wh) / 256, 0, 4095)
        luts.append(np.maximum.accumulate(v) / 4095)
    return luts


def apply_split(rgb, sp):
    if not (sp[1] or sp[3]):
        return rgb
    luts = split_luts(*sp)
    return np.stack([np.interp(rgb[..., c] * 255, np.arange(256), luts[c]) for c in range(3)], -1)


def apply_curves(rgb, curves):
    """R/G/B 257-knot tables (0..4095), knot i <-> input 16*i/4095 (Quasi model)."""
    xs = np.minimum(16 * np.arange(257), 4095) / 4095.0
    return np.stack([np.interp(rgb[..., c], xs, np.asarray(curves[c], float) / 4095.0) for c in range(3)], -1)


def render(look, rgb, wide=False):
    """look: dict with tone{h,m,s,b,w}, matrix[6], split[4], curves (3x257 or None), hue/light/sat[12]."""
    x = np.clip(np.asarray(rgb, float), 0, 1)
    if look.get("matrix") and any(look["matrix"]):
        x = apply_matrix(x, look["matrix"])
    if look.get("curves") is not None:
        x = apply_curves(x, look["curves"])
    if look.get("tone_lut") is not None:                       # proposed: arbitrary 256-knot luma tone LUT (delta, Q12)
        x = apply_luma_tone(x, np.asarray(look["tone_lut"], float) / 4096.0)
    t = look.get("tone", {})
    if any(t.get(k, 0) for k in "hmsbw"):
        x = apply_luma_tone(x, tone_delta(t.get("h", 0), t.get("m", 0), t.get("s", 0), t.get("b", 0), t.get("w", 0)))
    if look.get("split"):
        x = apply_split(x, look["split"])
    return apply_sectors(x, look["hue"], look["light"], look["sat"], wide)
